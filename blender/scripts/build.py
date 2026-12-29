"""ประกอบฉากสุดท้าย: ตัวละคร+ดาดฟ้า+ท่า+เอฟเฟกต์+กล้อง+แสง -> duel.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils import noise, Quaternion, Euler
import choreo as C, stage, preview, random
T, NF = C.T, C.NF
FR = np.arange(NF) + 1
ICE, GOLD = (.22, .68, 1.0), (1.0, .55, .08)
rnd = random.Random(42)

bpy.ops.wm.open_mainfile(filepath=f'{WORK}/chars.blend')
sc = preview.setup(1920, 1080, 8); preview.sun(); stage.build()
sc.frame_start, sc.frame_end = 1, NF
FX = coll('FX')

# ---------- node กลาง: เวลาเรื่อง (หยุดพร้อม hit-stop) ----------
st = bpy.data.node_groups.new('StoryTime', 'ShaderNodeTree'); st.interface.new_socket('T', in_out='OUTPUT', socket_type='NodeSocketFloat')
_v = st.nodes.new('ShaderNodeValue'); _v.name = 'T'; _o = st.nodes.new('NodeGroupOutput'); st.links.new(_v.outputs[0], _o.inputs[0])
fcurve(st, 'nodes["T"].outputs[0].default_value', 0, FR, T)
def story(g): x = g.n('ShaderNodeGroup'); x.node_tree = st; return x.outputs[0]
def oattr(g, n): return g.n('ShaderNodeAttribute', attribute_type='OBJECT', attribute_name=n).outputs['Fac']

# ---------- ตัวละคร ----------
BK = {}
for c in ('pakpong', 'min'):
    arm = bpy.data.objects[c]; q, l, pos, yaw, M = C.bake(c, T); BK[c] = M; bn = C.R[c]['bones']
    q = q.copy()
    for i in range(1, NF): q[i] = np.where((q[i] * q[i - 1]).sum(-1, keepdims=True) < 0, -q[i], q[i])
    for i, b in enumerate(bn):
        if np.abs(q[:, i] - np.array([1, 0, 0, 0])).max() < 1e-5: continue
        for k in range(4): fcurve(arm, f'pose.bones["{b}"].rotation_quaternion', k, FR, q[:, i, k])
    for k in range(3):
        fcurve(arm, 'pose.bones["J_Bip_C_Hips"].location', k, FR, l[:, k]); fcurve(arm, 'location', k, FR, pos[:, k])
    arm.rotation_mode = 'XYZ'; fcurve(arm, 'rotation_euler', 2, FR, yaw)
    # สีหน้า + ลิปซิงก์
    F = [C.face(c, t) for t in T]
    for o in (bpy.data.objects[c + '_Head'], bpy.data.objects[c + '_FaceParts']):
        for s in C.SHAPES:
            k = o.data.shape_keys.key_blocks.get(s)
            if k: k.slider_max = 1; fcurve(o.data.shape_keys, f'key_blocks["{s}"].value', 0, FR, [f[s] for f in F])
    # ผมแกว่งแบบสปริง + ลมดาดฟ้า
    hd = M[:, C.bone(c, 'C_Head')]; tip = hd[:, :3, 3] + np.array([0, 0, .1]); s = tip[0].copy(); v = np.zeros(3); rest = np.array(C.R[c]['rest'][C.bone(c, 'C_Head')])[:3, :3]; out = np.zeros((NF, 3))
    for i in range(NF):
        if i and np.linalg.norm(tip[i] - tip[i - 1]) > 1.2: s, v = tip[i].copy(), np.zeros(3)
        for _ in range(4): v += ((tip[i] - s) * 210 - v * 15) / 96; s += v / 96
        o_ = i / 24; wind = np.array([.35 + .30 * math.sin(o_ * 2.3) + .16 * math.sin(o_ * 5.1), .12 * math.sin(o_ * 1.7), .05 * math.sin(o_ * 3.3)]) * .055
        d = np.clip((s - tip[i]) * .5, -.10, .10) + wind; out[i] = rest @ (np.linalg.inv(hd[i, :3, :3]) @ d) / .06
    hk = bpy.data.objects[c + '_Hair'].data.shape_keys
    for k, n in enumerate(('sway_x', 'sway_y', 'sway_z')): fcurve(hk, f'key_blocks["{n}"].value', 0, FR, out[:, k])
    fcurve(hk, 'key_blocks["flutter"].value', 0, FR, [.5 * math.sin(i / 24 * 7) for i in range(NF)])

def bpos(c, b, t):
    """ตำแหน่งกระดูกใน world ณ story t"""
    return C.bake(c, [t])[4][0][C.bone(c, b)][:3, 3]

# ---------- ตัวช่วยคีย์ ----------
def window(o, s0, s1):
    on = (T >= s0) & (T < s1)
    if not on.any(): bpy.data.objects.remove(o); return None
    f0, f1 = FR[on][0], FR[on][-1] + 1
    for p in ('hide_render', 'hide_viewport'): fcurve(o, p, 0, [0, f0, f1], [1, 0, 1], 'CONSTANT')
    return FR[on], T[on]
def anim(o, s0, s1, fn, on2=False):
    """fn(u, t) -> dict(loc, rot, scale, a)"""
    r = window(o, s0, s1)
    if r is None: return
    f, t = r
    if on2 and len(t) > 3: t = np.repeat(t[::2], 2)[:len(t)]
    D = [fn((x - s0) / (s1 - s0), x) for x in t]
    for k, p in (('loc', 'location'), ('rot', 'rotation_euler'), ('scale', 'scale')):
        if k in D[0]:
            A = np.array([d[k] if np.ndim(d[k]) else [d[k]] * 3 for d in D], float)
            if (np.ptp(A, 0) < 1e-6).all(): setattr(o, p, A[0])
            else: [fcurve(o, p, i, f, A[:, i]) for i in range(3)]
    for k in ('a', 'cut'):
        if k in D[0]: o[k] = 0.; fcurve(o, f'["{k}"]', 0, f, [d[k] for d in D])

# ---------- วัสดุเอฟเฟกต์ ----------
def m_ice(name='ice', op=.82):
    m = bpy.data.materials.new(name); g = G(nodes(m)); geo = g.n('ShaderNodeNewGeometry'); lw = g.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .45
    f = g.math('MULTIPLY_ADD', g.vmath('DOT_PRODUCT', geo.outputs['True Normal'], (-.55, -.45, .70), 1), .5, .5)
    n = g.n('ShaderNodeTexNoise'); g.set(n.inputs['Vector'], geo.outputs['Position']); n.inputs['Scale'].default_value = 4.5; n.inputs['Detail'].default_value = 1
    f = g.math('ADD', f, g.math('MULTIPLY', g.step(n.outputs[0], .55, .01), .13))
    r = g.n('ShaderNodeValToRGB'); r.color_ramp.interpolation = 'CONSTANT'; g.set(r.inputs[0], f); e = r.color_ramp.elements
    e[0].color = (.045, .16, .42, 1); e[1].position = .34; e[1].color = (.10, .38, .80, 1)
    for p, cc in ((.55, (.26, .66, 1.0, 1)), (.76, (.62, .90, 1.0, 1)), (.93, (1.1, 1.15, 1.2, 1))): x = e.new(p); x.color = cc
    c = g.mix(g.step(lw.outputs['Facing'], .80, .03), r.outputs[0], (.9, 1.1, 1.25))
    g.out(g.mixs(op, g.transp(), g.emit(c, 1.05))); return m
def m_glowdis(name, col, e=2.5, kind='ring'):
    """ริบบิ้น/วงแหวนพลัง: ขอบสว่าง แตกสลายตาม a"""
    m = bpy.data.materials.new(name); g = G(nodes(m)); v, u = g.attr('v'), g.attr('u'); a = oattr(g, 'a')
    n = g.n('ShaderNodeTexNoise', noise_dimensions='2D'); cv = g.n('ShaderNodeCombineXYZ'); g.set(cv.inputs[0], g.math('MULTIPLY', u, 22)); g.set(cv.inputs[1], g.math('ADD', g.math('MULTIPLY', v, 1.6), g.math('MULTIPLY', a, 2))); g.set(n.inputs['Vector'], cv.outputs[0]); n.inputs['Scale'].default_value = 1
    prof = g.math('SUBTRACT', 1, g.math('POWER', g.math('ABSOLUTE', g.math('MULTIPLY_ADD', v, 2, -1)), 1.5))
    k = g.math('MULTIPLY', prof, g.math('ADD', .25, n.outputs[0])); th = g.math('MULTIPLY_ADD', a, .85, .06)
    on = g.math('GREATER_THAN', k, th); core = g.math('GREATER_THAN', k, g.math('ADD', th, .22))
    g.out(g.mixs(on, g.transp(), g.emit(g.mix(core, col, tuple(.75 + .35 * x for x in col)), e))); return m
def m_smoke(name, col, sh=(.52, .42, .62)):
    m = bpy.data.materials.new(name); g = G(nodes(m)); n = g.n('ShaderNodeTexNoise'); g.set(n.inputs['Vector'], g.n('ShaderNodeTexCoord').outputs['Object']); n.inputs['Scale'].default_value = 1.0; n.inputs['Detail'].default_value = .5
    a = oattr(g, 'a'); g.out(g.mixs(g.math('GREATER_THAN', n.outputs[0], g.math('MULTIPLY_ADD', a, .62, .12)), g.transp(), cel(g, col, shadow=sh, rim=.5))); return m
def m_trail(name, col, e=2.6, life=.16):
    m = bpy.data.materials.new(name); g = G(nodes(m)); age = g.math('DIVIDE', g.math('SUBTRACT', story(g), g.attr('birth')), life); v = g.attr('v')
    w = g.math('SUBTRACT', 1, age); prof = g.math('ABSOLUTE', g.math('MULTIPLY_ADD', v, 2, -1))
    n = g.n('ShaderNodeTexNoise', noise_dimensions='2D'); cv = g.n('ShaderNodeCombineXYZ'); g.set(cv.inputs[0], g.math('MULTIPLY', g.attr('birth'), 14)); g.set(cv.inputs[1], g.math('MULTIPLY', v, 7)); g.set(n.inputs['Vector'], cv.outputs[0]); n.inputs['Scale'].default_value = 1
    on = g.math('MULTIPLY', g.math('GREATER_THAN', age, 0), g.math('LESS_THAN', g.math('ADD', prof, g.math('MULTIPLY', n.outputs[0], .45)), g.math('ADD', w, .15))); on = g.math('MULTIPLY', on, g.math('LESS_THAN', age, 1))
    core = g.math('LESS_THAN', prof, g.math('MULTIPLY_ADD', w, .75, -.25)); g.out(g.mixs(on, g.transp(), g.emit(g.mix(core, col, tuple(.7 + .4 * x for x in col)), e))); return m
def m_solid(name, col, e): m = bpy.data.materials.new(name); g = G(nodes(m)); g.out(g.emit(col, e)); return m
def m_flow(name, col, e=2.6, speed=2.2):
    """เกลียวพลังไหลวนรอบตัว"""
    m = bpy.data.materials.new(name); g = G(nodes(m)); u, v = g.attr('u'), g.attr('v'); a = oattr(g, 'a')
    p = g.math('FRACT', g.math('SUBTRACT', g.math('MULTIPLY', u, 2.0), g.math('MULTIPLY', story(g), speed))); w = g.math('MULTIPLY', g.math('MULTIPLY', p, g.math('SUBTRACT', 1, p)), 4.0)
    prof = g.math('ABSOLUTE', g.math('MULTIPLY_ADD', v, 2, -1)); on = g.math('LESS_THAN', prof, g.math('SUBTRACT', g.math('MULTIPLY', w, a), .12)); core = g.math('LESS_THAN', prof, g.math('SUBTRACT', g.math('MULTIPLY', w, a), .55))
    on = g.math('MULTIPLY', on, g.math('GREATER_THAN', g.n('ShaderNodeCameraData').outputs['View Distance'], oattr(g, 'cut')))
    g.out(g.mixs(on, g.transp(), g.emit(g.mix(core, col, tuple(.75 + .35 * x for x in col)), e))); return m
MI, MIB = m_ice(), m_ice('ice_wall', .72)
RG, RB, RW = m_glowdis('ring_gold', GOLD), m_glowdis('ring_ice', ICE), m_glowdis('ring_white', (1, .9, .8), 1.6)
DUST, FROST = m_smoke('dust', (.66, .55, .50)), m_smoke('frost', (.62, .82, 1.0), (.55, .60, .85))
TG, TB = m_trail('trail_gold', GOLD), m_trail('trail_ice', ICE); FG, FB = m_flow('flow_gold', GOLD), m_flow('flow_ice', ICE, speed=1.4)
SG, SB, SW = m_solid('spark_gold', (1, .66, .18), 4), m_solid('spark_ice', (.45, .85, 1), 3.2), m_solid('flash', (1, .97, .9), 4)
ROCK = flat = bpy.data.materials.new('rock'); _g = G(nodes(ROCK)); _g.out(cel(_g, (.30, .27, .29), rim=.4))

# ---------- mesh ต้นแบบ ----------
def crystal(seed, r=.16, tip=1., base=.62, sides=6):
    q = random.Random(seed); V = []; F = []; n = sides; ph = q.random()
    ox, oy = q.uniform(-.25, .25) * r, q.uniform(-.25, .25) * r
    for z, k in ((0, base), (.62 + q.uniform(-.08, .08), 1)):
        for i in range(n): a = 2 * math.pi * i / n + ph; rr = r * k * q.uniform(.82, 1.1); V.append((math.cos(a) * rr, math.sin(a) * rr, z * tip + (q.uniform(-.07, .07) if z else 0)))
    V.append((ox, oy, tip))
    for i in range(n): j = (i + 1) % n; F += [(i, j, n + j, n + i), (n + i, n + j, 2 * n)]
    F.append(tuple(range(n))[::-1]); return V, F
CR = []
for i in range(6): v, f = crystal(i); me = mesh_obj(f'_cr{i}', v, f, MI, smooth=False, col=FX); CR.append(me.data); bpy.data.objects.remove(me)
def shard_me(name, mat, seed, long=1.8):
    q = random.Random(seed); V = [(q.uniform(-.1, .1), q.uniform(-.1, .1), long), (q.uniform(-.1, .1), q.uniform(-.1, .1), -long * .8)] + [(math.cos(a) * q.uniform(.35, .7), math.sin(a) * q.uniform(.35, .7), q.uniform(-.3, .3)) for a in (0, 1.7, 3.2, 4.8)]
    F = [(0, 2 + i, 2 + (i + 1) % 4) for i in range(4)] + [(1, 2 + (i + 1) % 4, 2 + i) for i in range(4)]; o = mesh_obj(name, V, F, mat, smooth=False, col=FX); me = o.data; bpy.data.objects.remove(o); return me
SH = {k: [shard_me(f'_{k}{i}', m, i, l) for i in range(3)] for k, m, l in (('ice', MI, 1.7), ('rock', ROCK, .8), ('gold', SG, 3.2), ('blue', SB, 2.6))}
def puff_me(i, mat):
    import bmesh
    bm = bmesh.new(); bmesh.ops.create_icosphere(bm, subdivisions=3, radius=1)
    for v in bm.verts: v.co *= 1 + .38 * noise.noise(v.co * 1.5 + Vector((i * 9, 0, 0))) + .10 * noise.noise(v.co * 4 + Vector((0, i * 7, 0)))
    me = bpy.data.meshes.new(f'_puff{i}{mat.name}'); bm.to_mesh(me); bm.free(); me.materials.append(mat); me.shade_smooth(); return me
PU = {m.name: [puff_me(i, m) for i in range(4)] for m in (DUST, FROST)}
def inst(me, name, shadow=False): o = bpy.data.objects.new(name, me); FX.objects.link(o); o.visible_shadow = shadow; return o

# ---------- เอฟเฟกต์ ----------
def shards(kind, t0, org, n, speed, dirv=(0, 0, 1), spread=1., size=.05, dur=.9, grav=9., drag=1.5):
    org, dirv = np.array(org, float), np.array(dirv, float)
    for i in range(n):
        r = np.array([rnd.gauss(0, 1) for _ in range(3)]); r /= np.linalg.norm(r); v = dirv + r * spread; v = v / (np.linalg.norm(v) + 1e-6) * speed * rnd.uniform(.35, 1.15); w = [rnd.uniform(-14, 14) for _ in range(3)]; sz = size * rnd.uniform(.4, 1.6); d = dur * rnd.uniform(.6, 1.1); p0 = org + r * .06
        align = kind in ('gold', 'blue')
        def fn(u, t, v=v, w=w, sz=sz, p0=p0):
            x = t - t0; k = (1 - math.exp(-drag * x)) / drag; p = p0 + v * k; p[2] -= .5 * grav * x * x; vel = v * math.exp(-drag * x) - np.array([0, 0, grav * x])
            if p[2] < sz * .5: p[2] = sz * .5
            rot = tuple(Vector(vel).to_track_quat('Z', 'Y').to_euler()) if align else (w[0] * x, w[1] * x, w[2] * x)
            return dict(loc=p, rot=rot, scale=sz * min(1, (1 - u) * 3.2))
        anim(inst(rnd.choice(SH[kind]), f'{kind}_shard'), t0, t0 + d, fn)
def puffs(t0, org, n, r=.5, size=.35, dur=.9, dirv=(0, 0, 0), up=.4, mat='dust', delay=0):
    for i in range(int(n * 1.7)):
        a = rnd.uniform(0, 6.28); s = .68 * size * rnd.uniform(.6, 1.35); d = dur * rnd.uniform(.7, 1.2); ts = t0 + rnd.random() * delay; o0 = np.array(org, float) + np.array([math.cos(a), math.sin(a), 0]) * r * .3; vv = np.array([math.cos(a) * r, math.sin(a) * r, up * rnd.uniform(.3, 1)]) + np.array(dirv, float) * rnd.uniform(.4, 1.1); ro = rnd.uniform(0, 6)
        def fn(u, t, s=s, o0=o0, vv=vv, ro=ro): e = 1 - (1 - u) ** 2.5; return dict(loc=o0 + vv * e + np.array([0, 0, s * .4]), rot=(ro, u * 1.2, ro), scale=s * (.35 + .85 * e), a=max(0, u - .05) / .95)
        anim(inst(rnd.choice(PU[mat]), 'puff'), ts, ts + d, fn, on2=True)
def ring_mesh(name, mat, n=72, inner=.80, jag=0., h=0.):
    V, F, U, VV = [], [], [], []
    for i in range(n + 1):
        a = 2 * math.pi * i / n; k = 1 + jag * noise.noise(Vector((math.cos(a) * 2, math.sin(a) * 2, 3)))
        for j, r in enumerate((inner, 1.)): V.append((math.cos(a) * r * k, math.sin(a) * r * k, h * j)); U.append(i / n); VV.append(j)
    for i in range(n): F.append((2 * i, 2 * i + 1, 2 * i + 3, 2 * i + 2))
    # แบ่งตามรัศมีให้ attribute v ไล่ค่า
    o = mesh_obj(name, V, F, mat, col=FX); fattr(o, 'u', U); fattr(o, 'v', VV); o.visible_shadow = False; return o
def ring(t0, pos, normal, r0, r1, dur, mat, inner=.72, jag=.06, h=0.):
    o = ring_mesh('ring', mat, inner=inner, jag=jag, h=h); q = Vector(normal).to_track_quat('Z', 'Y').to_euler(); sp = rnd.uniform(0, 6)
    anim(o, t0, t0 + dur, lambda u, t: dict(loc=pos, rot=tuple(q), scale=r0 + (r1 - r0) * (1 - (1 - u) ** 3), a=u ** 1.3))
def flash(t0, pos, size, dur=.09, n=11, mat=None):
    """ดาวกระแทก หันเข้ากล้อง"""
    V, F = [], []; q = random.Random(int(t0 * 100))
    for i in range(n): a = 2 * math.pi * i / n + q.uniform(-.15, .15); L = q.uniform(.5, 1.25); w = q.uniform(.07, .13); b = len(V); V += [(math.cos(a) * L, math.sin(a) * L, 0), (math.cos(a + 1.57) * w, math.sin(a + 1.57) * w, 0), (math.cos(a - 1.57) * w, math.sin(a - 1.57) * w, 0)]; F.append((b, b + 1, b + 2))
    b = len(V); V += [(math.cos(k * .524) * .22, math.sin(k * .524) * .22, .01) for k in range(12)]; F.append(tuple(range(b, b + 12))); o = mesh_obj('flash', V, F, mat or SW, smooth=False, col=FX); o.visible_shadow = False
    i0 = int(np.searchsorted(T, t0 - 1e-6)); fr = [i for i in range(i0, min(NF, i0 + 3))]; o.rotation_mode = 'XYZ'; A = []
    for j, i in enumerate(fr):
        loc = C.camera(T[i], i)[0]; d = Vector(loc) - Vector(pos); A.append([*(Vector(pos) + d.normalized() * .25), *d.to_track_quat('Z', 'Y').to_euler(), size * (.62, .42, .2)[j]])
    A = np.array(A); f = FR[fr]
    for p in ('hide_render', 'hide_viewport'): fcurve(o, p, 0, [0, f[0], f[-1] + 1], [1, 0, 1], 'CONSTANT')
    for k in range(3): fcurve(o, 'location', k, f, A[:, k]); fcurve(o, 'rotation_euler', k, f, A[:, 3 + k]); fcurve(o, 'scale', k, f, A[:, 6])
def trail(c, b1, b2, s0, s1, mat, ext=1.25, w=1.):
    """ริบบิ้นตามแนวหมัด/เท้า"""
    ts = np.arange(s0, s1, 1 / 144); M = C.bake(c, ts)[4]; A, B_ = M[:, C.bone(c, b1), :3, 3], M[:, C.bone(c, b2), :3, 3]; A = B_ + (A - B_) * (1 - w); T2 = B_ + (B_ - M[:, C.bone(c, b1), :3, 3]) * (ext - 1)
    V, F, BI, VV = [], [], [], []
    for i in range(len(ts)):
        for j in range(5): V.append(A[i] + (T2[i] - A[i]) * j / 4); BI.append(ts[i]); VV.append(j / 4)
    for i in range(len(ts) - 1):
        for j in range(4): k = i * 5 + j; F.append((k, k + 1, k + 6, k + 5))
    o = mesh_obj('trail', V, F, mat, col=FX); fattr(o, 'birth', BI); fattr(o, 'v', VV); o.visible_shadow = False; window(o, s0, s1 + .2)
def closeup(c, t):
    d = float(np.linalg.norm((C.camera(t, 0)[0] - C.root(c, t)[0])[:2])); return d + .10 if d < 1.9 else 0.
def helix(c, s0, s1, mat, n=4, rad=.55, hh=1.9, amp=1., wid=.10):
    """เกลียวพลังพันรอบตัว (แบบวงทองของมินในภาพปก)"""
    for i in range(n):
        q = random.Random(i * 7 + int(s0 * 10)); V, F, U, VV = [], [], [], []; turns = q.uniform(1.1, 1.8); ph = q.uniform(0, 6.28); r = rad * q.uniform(.75, 1.45); z0 = q.uniform(.0, .35); tl = q.uniform(-.25, .25); m = 90; sg = 1 if i % 3 else -1
        for k in range(m + 1):
            u = k / m; a = ph + sg * turns * 2 * math.pi * u; rr = r * (.75 + .5 * math.sin(u * 3.1)); z = z0 + hh * u * .85 + tl * math.cos(a)
            for j in (0, .5, 1): V.append((math.cos(a) * rr * (1 + (j - .5) * .10), math.sin(a) * rr * (1 + (j - .5) * .10), z + (j - .5) * wid)); U.append(u); VV.append(j)
        for k in range(m):
            for j in (0, 1): F.append((k * 3 + j, k * 3 + j + 1, k * 3 + j + 4, k * 3 + j + 3))
        o = mesh_obj('helix', V, F, mat, col=FX); fattr(o, 'u', U); fattr(o, 'v', VV); o.visible_shadow = False
        anim(o, s0, s1, lambda u, t, sg=sg: dict(loc=C.root(c, t)[0], rot=(0, 0, sg * t * 2.5), scale=1, a=amp * min(1, u * 5, (1 - u) * 6), cut=closeup(c, t)))
def spike(pos, h, lean, t0, t1, delay=0., wide=1., mat=None, over=1.18):
    o = inst(rnd.choice(CR), 'spike', shadow=True); ro = (lean[1] + rnd.uniform(-.1, .1), lean[0] + rnd.uniform(-.1, .1), rnd.uniform(0, 6)); ts = t0 + delay
    if mat: o.material_slots[0].link = 'OBJECT'; o.material_slots[0].material = mat
    def fn(u, t): x = (t - ts) / .13; k = over * C.ss(x) if x < 1 else 1 + (over - 1) * math.exp(-(t - ts - .13) * 14); return dict(loc=(pos[0], pos[1], pos[2] - .05), rot=ro, scale=(h * wide * (.5 + .5 * min(1, k)), h * wide * (.5 + .5 * min(1, k)), h * k))
    anim(o, ts, t1, fn)

# ===== ลำดับเหตุการณ์ =====
P0 = lambda c, t: C.root(c, t)[0]
helix('pakpong', 2.5, 5.2, FB, n=2, rad=.5, amp=.6, wid=.05)
helix('min', 5.6, 8.5, FG, n=5, rad=.55, amp=1., wid=.10)
puffs(7.72, (3.4, 0, 0), 9, r=.7, size=.32, dirv=(.8, 0, 0)); ring(7.74, (3.4, 0, .06), (0, 0, 1), .3, 2.2, .45, RG); ring(7.76, (3.0, 0, .9), (-1, 0, .1), .2, 1.4, .3, RW)
shards('rock', 7.74, (3.4, 0, .1), 14, 5, (.4, 0, 1), .8, .045, .8)
for i in range(5): puffs(7.85 + i * .12, (P0('min', 7.85 + i * .12)[0], 0, 0), 2, r=.25, size=.18, dur=.5, dirv=(.4, 0, 0))
trail('min', 'L_LowerArm', 'L_Hand', 8.56, 8.84, TG); trail('min', 'R_LowerArm', 'R_Hand', 9.02, 9.30, TG); trail('min', 'R_LowerArm', 'R_Hand', 9.55, 9.86, TG)
h = bpos('min', 'L_Hand', 8.76); flash(8.76, h, .35, .07); shards('gold', 8.76, h, 8, 5, (-1, 0, .3), .9, .016, .35)
ring(9.21, bpos('min', 'R_Hand', 9.21), (-1, 0, 0), .1, .7, .25, RG)
trail('pakpong', 'R_LowerArm', 'R_Hand', 9.92, 10.16, TB)
def hit(t, pos, d, ice, big=1.):
    m, k = (RB, 'blue') if ice else (RG, 'gold')
    flash(t, pos, .75 * big, .10); ring(t, pos, d, .1, 1.15 * big, .32, m); ring(t + .03, pos, d, .1, .7 * big, .25, RW); shards(k, t, pos, int(12 * big), 7 * big, d, .9, .020 * big, .45)
    if ice: shards('ice', t, pos, int(10 * big), 4.5 * big, d, .9, .035 * big, .8)
hit(10.07, bpos('pakpong', 'R_Hand', 10.07) + np.array([.08, 0, 0]), (1, 0, .2), True)
trail('pakpong', 'R_LowerArm', 'R_Hand', 10.50, 10.72, TB, ext=1.6); hit(10.62, bpos('pakpong', 'R_Hand', 10.62) + np.array([.12, 0, 0]), (1, 0, .1), True, .75)
trail('min', 'R_LowerLeg', 'R_Foot', 11.10, 11.46, TG, ext=1.35); hit(11.30, bpos('min', 'R_Foot', 11.30), (-1, 0, .1), False, 1.1); puffs(11.32, (-2.1, 0, 0), 5, r=.4, size=.22, dirv=(-.6, 0, 0))
trail('min', 'L_LowerLeg', 'L_Foot', 11.95, 12.36, TG, ext=1.35); trail('pakpong', 'R_LowerLeg', 'R_Foot', 12.66, 13.02, TB, ext=1.4)
kp = bpos('pakpong', 'R_Foot', 12.89) + np.array([.14, 0, 0]); hit(12.89, kp, (1, 0, .25), True, 1.7); ring(12.95, kp + np.array([.5, 0, .05]), (1, 0, .2), .2, 2.2, .5, RB, inner=.86); puffs(12.92, (-1.9, 0, 0), 7, r=.8, size=.3)
puffs(13.55, (2.4, 0, 0), 4, r=.3, size=.25, dirv=(.6, 0, 0))
for i in range(8): puffs(13.80 + i * .07, (P0('min', 13.80 + i * .07)[0] - .2, 0, 0), 2, r=.25, size=.26, dur=.8, dirv=(-.3, 0, 0))
shards('rock', 13.82, (3.2, 0, .05), 14, 3.5, (-.6, 0, 1), .7, .035, .7)
# น้ำแข็งไล่จากมือปกป้อง -> มิน
g0 = bpos('pakpong', 'R_Hand', 14.35); ring(14.33, (g0[0], 0, .05), (0, 0, 1), .2, 2.4, .5, RB); puffs(14.33, (g0[0], 0, 0), 6, r=.6, size=.25, mat='frost'); helix('pakpong', 13.95, 14.7, FB, n=4, rad=.6, wid=.08)
for i in range(46):
    u = i / 45; x = -1.35 + 6.1 * u; w = .25 + .55 * u; y = rnd.uniform(-w, w); hgt = (.45 + 1.15 * u) * rnd.uniform(.55, 1.15) * (1.15 - .5 * abs(y) / w)
    spike((x, y, 0), hgt, (.30 + rnd.uniform(0, .25), -y * .55), 14.38, 16.95 if x < .4 else 23.0, delay=u * .62 + rnd.random() * .04, wide=.95)
    if i % 5 == 0: puffs(14.38 + u * .62, (x, y, 0), 2, r=.4, size=.28, dur=.8, mat='frost'); shards('ice', 14.38 + u * .62, (x, y, .3), 4, 4, (.3, 0, 1), .6, .03, .8)
puffs(15.08, (3.7, 0, 0), 7, r=.6, size=.3); ring(15.10, (3.7, 0, .05), (0, 0, 1), .2, 1.8, .4, RG); helix('min', 15.1, 16.52, FG, n=5, rad=.6, wid=.10)
trail('min', 'R_LowerArm', 'R_Hand', 16.05, 16.62, TG, ext=1.8, w=1.0)
# กำแพงน้ำแข็ง แล้วแตก
for i in range(11):
    y = -1.05 + .21 * i; spike((-1.42 + .06 * abs(i - 5) + rnd.uniform(-.05, .05), y, 0), 2.25 - .20 * abs(i - 5) + rnd.uniform(-.1, .15), (.10, -y * .12), 15.92, 16.525, delay=.02 * abs(i - 5), wide=1.25, mat=MIB)
puffs(15.92, (-1.4, 0, 0), 8, r=.9, size=.28, mat='frost'); ip = np.array([-1.40, -.05, 1.18])
hit(16.52, ip, (-1, 0, .1), False, 2.4); ring(16.55, (-1.4, 0, .06), (0, 0, 1), .3, 4.2, .6, RG, inner=.84); ring(16.60, ip, (1, 0, 0), .3, 3.0, .5, RW, inner=.88)
for z in (.4, .9, 1.4, 1.9): shards('ice', 16.525, (-1.45, 0, z), 26, 8.5, (-.9, 0, .35), .9, .085, 1.3, drag=1.2)
shards('gold', 16.53, ip, 26, 11, (-1, 0, .2), .8, .026, .6); puffs(16.54, (-1.5, 0, 0), 12, r=1.3, size=.42, mat='frost', delay=.05); puffs(16.6, (-1.0, 0, 0), 9, r=1.2, size=.4, delay=.05)
for i in range(9): puffs(16.62 + i * .07, (P0('pakpong', 16.62 + i * .07)[0] + .2, 0, 0), 2, r=.25, size=.24, dur=.8, dirv=(.3, 0, 0), mat='frost' if i % 2 else 'dust')
# ปล่อยพลังสุดท้าย
helix('pakpong', 17.7, 20.6, FB, n=6, rad=.62, wid=.08); helix('min', 18.75, 20.6, FG, n=7, rad=.62, wid=.12)
for t in (18.75, 19.2, 19.65, 20.1): ring(t, (1.5, 0, .05), (0, 0, 1), .2, 2.6, .5, RG)
for t in (17.7, 18.2, 18.7, 19.4, 20.0): ring(t, (-5.2, 0, .05), (0, 0, 1), .2, 2.6, .55, RB)
for i in range(16):                                                                     # ผลึกลอยรอบปกป้อง
    a = 2 * math.pi * i / 16 + rnd.uniform(-.2, .2); r = rnd.uniform(.75, 1.5); z = rnd.uniform(.5, 2.2); s = rnd.uniform(.05, .12); ph = rnd.uniform(0, 6)
    anim(inst(rnd.choice(SH['ice']), 'float'), 17.75 + rnd.random() * .5, 21.0, lambda u, t, a=a, r=r, z=z, s=s, ph=ph: dict(loc=P0('pakpong', t) + np.array([math.cos(a + t * .7) * r, math.sin(a + t * .7) * r, z + .08 * math.sin(t * 3 + ph)]), rot=(ph * .1 + .2, .2, t * 1.5 + ph), scale=s * min(1, u * 8)))
for i in range(26):
    a = rnd.uniform(0, 6.28); r = rnd.uniform(.8, 2.4); spike((-5.2 + math.cos(a) * r, math.sin(a) * r, 0), rnd.uniform(.25, .85), (math.cos(a) * .5, -math.sin(a) * .5), 17.75, 23.0, delay=rnd.random() * .9)
for i in range(22): shards('rock', 18.9 + i * .06, (1.5 + rnd.uniform(-.9, .9), rnd.uniform(-.8, .8), .05), 1, 2.2, (0, 0, 1), .15, .05, 1.0, grav=1.0)
for c, s in (('pakpong', 'frost'), ('min', 'dust')):
    for i in range(9): t = 20.65 + i * .07; p = P0(c, t); puffs(t, (p[0], 0, 0), 2, r=.3, size=.28, dur=.6, mat=s, dirv=(-.5 if c == 'pakpong' else .5, 0, 0))
trail('pakpong', 'R_LowerArm', 'R_Hand', 21.12, 21.40, TB, ext=1.6); trail('min', 'R_LowerArm', 'R_Hand', 21.08, 21.40, TG, ext=1.6)
# ปะทะ
CP = np.array([-1.10, -.02, 1.12]); hit(21.36, CP, (0, -1, .1), True, 2.0); hit(21.37, CP, (0, -1, .1), False, 2.0)
m = bpy.data.materials.new('clash'); g = G(nodes(m)); geo = g.n('ShaderNodeNewGeometry'); s = g.n('ShaderNodeSeparateXYZ'); g.set(s.inputs[0], geo.outputs['Normal']); n = g.n('ShaderNodeTexNoise', noise_dimensions='4D'); g.set(n.inputs['Vector'], geo.outputs['Normal']); g.set(n.inputs['W'], g.math('MULTIPLY', story(g), 7)); n.inputs['Scale'].default_value = 2.5
k = g.step(g.math('ADD', s.outputs[0], g.math('MULTIPLY_ADD', n.outputs[0], 1.4, -.7)), 0, .02); lw = g.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5; c_ = g.mix(k, ICE, GOLD); c_ = g.mix(g.step(g.math('ADD', lw.outputs['Facing'], g.math('MULTIPLY', n.outputs[0], .35)), .62, .02), (1.1, 1.08, 1.05), c_)
g.out(g.mixs(g.math('LESS_THAN', g.math('ADD', lw.outputs['Facing'], g.math('MULTIPLY', n.outputs[0], .3)), 1.02), g.transp(), g.emit(c_, 2.2)))
o = inst(puff_me(9, m), 'clash'); anim(o, 21.36, 23.0, lambda u, t: dict(loc=CP, rot=(0, 0, 0), scale=.16 + .20 * C.ss(u * 3) + .025 * math.sin(t * 60) + (0 if u < .72 else 7 * ((u - .72) / .28) ** 2)))
for j, (mt, sg) in enumerate(((SB, -1), (SG, 1))):                                      # ลำแสงแตกแฉก
    for i in range(16):
        a, b = rnd.uniform(-1.25, 1.25), rnd.uniform(-1, 1); d = Vector((sg * math.cos(a), b * .7, math.sin(a))).normalized(); v = [(0, .018, 0), (0, -.018, 0), (.018, 0, 0), (-.018, 0, 0), (0, 0, 1)]
        o = mesh_obj('ray', v, [(0, 2, 4), (2, 1, 4), (1, 3, 4), (3, 0, 4)], mt, smooth=False, col=FX); o.visible_shadow = False; ph = rnd.uniform(0, 6); L = rnd.uniform(1.2, 3.2); q = d.to_track_quat('Z', 'Y').to_euler()
        anim(o, 21.40 + rnd.random() * .5, 23.0, lambda u, t, q=q, ph=ph, L=L: dict(loc=CP, rot=tuple(q), scale=(1 + u, 1 + u, L * (.55 + .45 * math.sin(t * 24 + ph)) * min(1, u * 5))), on2=True)
for i in range(7): t = 21.42 + i * .20; ring(t, CP, (rnd.uniform(-.5, .5), -1, rnd.uniform(-.3, .3)), .3, 2.6 + i * .3, .5, (RB, RG)[i % 2], inner=.86); ring(t + .08, (CP[0], 0, .06), (0, 0, 1), .4, 5.5, .6, (RG, RB)[i % 2], inner=.88)
for i in range(9): t = 21.40 + i * .15; shards('gold', t, CP, 6, 9, (.9, 0, .4), .8, .022, .5); shards('blue', t, CP, 6, 9, (-.9, 0, .4), .8, .022, .5); shards('rock', t, (CP[0] + rnd.uniform(-1.4, 1.4), rnd.uniform(-1, 1), .05), 3, 3.5, (0, 0, 1), .3, .05, .9, grav=2.5)
puffs(21.40, (-1.1, 0, 0), 14, r=2.6, size=.45, dur=1.1, delay=.8)
# หลังระเบิด: ดอกไม้น้ำแข็งขอบทอง + เกล็ดระยิบ
for i in range(64):
    a = rnd.uniform(0, 2 * math.pi); r = 1.9 + abs(rnd.gauss(0, .8))
    if math.sin(a) < -.15 and r < 3.4: r += 1.9
    if r > 4.6: continue
    x, y = -1.15 + math.cos(a) * r, math.sin(a) * r * .85
    if y < -2.2: continue
    k = max(0, 1.6 - abs(r - 2.3)); spike((x, y, 0), (.45 + .95 * k * max(.25, math.sin(a) * .7 + .4)) * rnd.uniform(.7, 1.2), (math.cos(a) * .62, -math.sin(a) * .62), 22.5, 30, wide=1.05)
for i in range(110):
    x, y, z = rnd.uniform(-6, 4), rnd.uniform(-4, 6), rnd.uniform(.2, 4.2); s = rnd.uniform(.008, .022); ph = rnd.uniform(0, 6); o = inst(rnd.choice(SH['blue' if i % 3 else 'gold']), 'glitter')
    anim(o, 23.0, 28.4, lambda u, t, x=x, y=y, z=z, s=s, ph=ph: dict(loc=(x + .25 * math.sin(t * .9 + ph) + (t - 23) * .12, y, max(.05, z - (t - 23) * .28)), rot=(t + ph, ph, t * 2), scale=(s, s, s * .45 * (1.1 + math.sin(t * 5 + ph)))))
for i in range(7): puffs(23.0, (-4 + i, 2.6 + (i % 3) * .5, 0), 2, r=.8, size=.5, dur=2.4, mat='frost')

# ---------- พลังเรืองแสงบนตัว + ไฟ ----------
PW = {'pakpong': [(0, .7), (2.6, .8), (3.2, 1.6), (9.8, 1), (10.07, 2.2), (10.8, 1), (12.9, 2.4), (13.6, 1), (14.3, 2.6), (15.9, 2.2), (17, .8), (17.8, 2.6), (22.9, 3), (23.05, .5), (30, .5)],
      'min': [(0, .7), (5.4, .9), (7.2, 2.2), (9, 1.6), (13, .7), (14.8, 1.8), (16.5, 2.8), (17.2, .9), (18.9, 2.8), (22.9, 3), (23.05, .35), (30, .5)]}
for c in PW:
    w = np.interp(T, *zip(*PW[c]))
    for mn in (c + '_wrapglow', c + '_gem'): fcurve(bpy.data.materials[mn].node_tree, 'nodes["power"].outputs[0].default_value', 0, FR, w)
    nt = bpy.data.materials[c + '_iris'].node_tree; e = next(n for n in nt.nodes if n.type == 'EMISSION'); fcurve(nt, f'nodes["{e.name}"].inputs[1].default_value', 0, FR, 1.1 + np.maximum(0, w - 1.8) * .55)
def light(nm, scale, keys, path):
    ng = bpy.data.node_groups['PowerLights']; fcurve(ng, f'nodes["{nm}_e"].outputs[0].default_value', 0, FR, np.interp(T, *zip(*keys)) * scale)
    for k in range(3): fcurve(ng, f'nodes["{nm}_pos"].inputs[{k}].default_value', 0, FR, path[:, k])
hp = BK['pakpong'][:, C.bone('pakpong', 'R_Hand'), :3, 3].copy(); hm = BK['min'][:, C.bone('min', 'R_Hand'), :3, 3].copy()
light('ice', .011, [(0, 0), (2.8, 4), (5.2, 4), (5.3, 0), (10.0, 0), (10.07, 45), (10.4, 0), (12.8, 0), (12.89, 80), (13.3, 0), (14.2, 0), (14.4, 60), (15.0, 10), (16.5, 25), (17.0, 0), (17.6, 6), (18.6, 26), (20.4, 30), (21.3, 45), (21.36, 120), (22.9, 220), (23.0, 0), (30, 0)], hp + np.array([.12, -.25, .1]))
light('gold', .011, [(0, 0), (6.9, 3), (7.6, 40), (8.4, 24), (9.8, 10), (11.2, 5), (11.3, 50), (11.6, 4), (13.0, 0), (15.1, 12), (16.4, 30), (16.52, 160), (16.9, 0), (18.7, 5), (19.6, 32), (21.3, 45), (21.36, 120), (22.9, 220), (23.0, 0), (30, 0)], hm + np.array([-.12, -.25, .1]))

# ---------- กล้อง + ความหนาเส้น ----------
cam = bpy.data.objects.new('Camera', bpy.data.cameras.new('Camera')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 2000; cam.data.clip_start = .03; cam.rotation_mode = 'QUATERNION'
L, Q, LN = [], [], []
for i, t in enumerate(T):
    loc, tg, lens, roll = C.camera(t, i); q = (Vector(tg) - Vector(loc)).to_track_quat('-Z', 'Y') @ Quaternion((0, 0, 1), roll)
    if Q and q.dot(Q[-1]) < 0: q.negate()
    L.append(loc); Q.append(q); LN.append(lens)
L = np.array(L)
for k in range(3): fcurve(cam, 'location', k, FR, L[:, k], 'CONSTANT')
for k in range(4): fcurve(cam, 'rotation_quaternion', k, FR, [q[k] for q in Q], 'CONSTANT')
fcurve(cam.data, 'lens', 0, FR, LN, 'CONSTANT')
for c in ('pakpong', 'min'):
    d = np.linalg.norm(L - BK[c][:, C.bone(c, 'C_Chest'), :3, 3], axis=1); th = np.clip(d / np.array(LN) * .030, .0007, .0048)
    for o in bpy.data.collections['CH_' + c].objects:
        if 'Outline' in o.modifiers: k = .55 if any(x in o.name for x in ('Badge', 'Buckle')) else .85 if 'Hair' in o.name else 1.; fcurve(o, 'modifiers["Outline"].thickness', 0, FR, -th * k)
# มาร์กเกอร์ช็อต
for i, s in enumerate(C.SHOTS):
    k = int(np.searchsorted(T, s[0]));
    if k < NF: sc.timeline_markers.new(f'S{i+1:02d}', frame=k + 1)
print('objects', len(bpy.data.objects))
bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/duel.blend', compress=True)
