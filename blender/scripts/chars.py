"""Remodel ปกป้อง + มิน จากโมเดลในเกม ให้ใกล้ภาพปก: ผมใหม่ทั้งหัว เสื้อ/กางเกงมีมิติ
เข็มขัด เข็มกลัดคริสตัล ผ้าพันแขนเรืองแสง และวัสดุเซลเชด  -> chars.blend"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
from mathutils.bvhtree import BVHTree
from mathutils import noise
import random

CFG = {
 'pakpong': dict(glow=(.18, .72, 1.0), hair=((.012, .013, .026), (.035, .04, .075), (.20, .27, .46)), belt=(.02, .02, .025), skin=(1, .985, .98)),
 'min':     dict(glow=(1.0, .62, .10), hair=((.055, .020, .012), (.125, .046, .024), (.42, .19, .09)), belt=(.13, .06, .03), skin=(1.0, .96, .92)),
}


def tex_mat(c, n, alpha=False, tint=None, rim=.0, unlit=False, gain=1.0, shadow=SHADOW):
    m = bpy.data.materials.new(f'{c}_{n}'); g = G(nodes(m))
    t = g.n('ShaderNodeTexImage'); t.image = bpy.data.images.load(f'{SRC}/tex/{c}/{n}.png', check_existing=True)
    if not alpha: t.image.alpha_mode = 'NONE'          # เท็กซ์เจอร์ผิวบางส่วนมี alpha=0 ถ้าไม่ปิดจะกลายเป็นสีดำ
    col = t.outputs[0]
    if tint: col = g.mix(1, col, tint, 'MULTIPLY')
    s = g.emit(col, gain) if unlit else cel(g, col, rim=rim, shadow=shadow)
    if alpha: s = g.mixs(t.outputs[1], g.transp(), s)
    g.out(s); return m


def flat_mat(name, col, rim=.35, glow=None, shadow=SHADOW):
    m = bpy.data.materials.new(name); g = G(nodes(m)); g.out(cel(g, col, rim=rim, glow=glow, shadow=shadow)); return m


def glow_mat(name, col, e=3.0):
    m = bpy.data.materials.new(name); g = G(nodes(m))
    v = g.n('ShaderNodeValue', name='power', label='power'); v.outputs[0].default_value = 1
    g.out(g.emit(col, g.math('MULTIPLY', v.outputs[0], e))); return m


def hair_mat(c, cols):
    m = bpy.data.materials.new(f'{c}_hair'); g = G(nodes(m))
    t, s = g.attr('t'), g.attr('side'); r = g.attr('rnd')
    base = g.mix(g.step(t, .55, .4), cols[0], cols[1])
    base = g.mix(g.math('MULTIPLY', r, .35), base, cols[1])
    # วงแหวนประกายผม ขอบหยัก
    c0 = g.math('ADD', .30, g.math('MULTIPLY', r, .10))
    w = g.math('SUBTRACT', .075, g.math('MULTIPLY', g.math('ABSOLUTE', s), .085))
    ring = g.math('SUBTRACT', w, g.math('ABSOLUTE', g.math('SUBTRACT', t, c0)))
    base = g.mix(g.math('MULTIPLY', g.step(ring, .0, .008), .75), base, cols[2])
    g.out(cel(g, base, rim=.32 if c == 'pakpong' else .5, shadow=(.52, .46, .72))); return m


# ---------- ผม ----------
def clump(V, F, A, path, W, T, side, rnd):
    """กลีบผมปลายแหลม หน้าตัดหกเหลี่ยมมีสันกลาง"""
    n = len(path); base = len(V); K = 6
    prev = None
    for i, (p, nrm) in enumerate(path):
        t = i / (n - 1)
        d = (path[min(i + 1, n - 1)][0] - path[max(i - 1, 0)][0]).normalized()
        b = d.cross(nrm).normalized(); u = b.cross(d).normalized()
        w = W * min(1, .6 + 1.3 * t) * (1 - t) ** .62 * (1 + .25 * t) + .0001; h = T * (1 - t) ** .8 + .0001
        for k, (x, y) in enumerate(((-1, 0), (-.5, .62), (0, 1), (.5, .62), (1, 0), (0, -.45))):
            V.append(p + b * x * w + u * y * h); A['t'].append(t); A['side'].append(x); A['rnd'].append(rnd)
        if i:
            for k in range(K):
                a, c = base + (i - 1) * K + k, base + (i - 1) * K + (k + 1) % K
                F.append((a, c, c + K, a + K))
    F.append(tuple(base + k for k in range(K))[::-1])


def build_hair(c, C, R, col):
    """C ศูนย์กลางกะโหลก, R รัศมี (x,y,z)"""
    rnd = random.Random(11 if c == 'pakpong' else 5); wavy = c == 'min'
    V, F, A = [], [], dict(t=[], side=[], rnd=[])
    tilt = Matrix.Rotation(math.radians(-16), 3, 'X')          # ขวัญเอียงไปด้านหลัง

    def path(phi, th0, th1, lift=.03, flick=0., drift=0., wave=0., off=.012, seg=13, curl_ph=0.):
        """เลื้อยตามกะโหลกจากขวัญ แล้วห้อยลงเมื่อพ้นแนวกว้างสุด (หน่วยเมตร)"""
        P = []
        for i in range(seg):
            t = i / (seg - 1); th = math.radians(th0 + (th1 - th0) * t); ph = phi + drift * t * t
            if wave: ph += wave * math.sin(t * 7.0 + curl_ph) * (.25 + t)
            q = min(th, math.pi / 2)
            r = off + lift * math.sin(t * math.pi * .8) + flick * t ** 3
            if wave: r += wave * .13 * math.cos(t * 7.0 + curl_ph) * t
            d = tilt @ Vector((math.sin(q) * math.sin(ph), -math.sin(q) * math.cos(ph), math.cos(q)))
            n_ = Vector((d.x, d.y, max(d.z, 0) + .1)).normalized()
            p = C + Vector((d.x * R.x, d.y * R.y, d.z * R.z)) + n_ * r
            p.z -= max(0, th - math.pi / 2) * .14
            P.append((p, n_))
        return P
    J = lambda a: rnd.uniform(-a, a)
    # หมวกผมด้านใน
    n1, n2 = 28, 12; b0 = len(V)
    for i in range(n2 + 1):
        for k in range(n1):
            ph = 2 * math.pi * k / n1; fr = .5 + .5 * math.cos(ph)
            th = math.radians((128 - 46 * fr ** 1.5) * i / n2); q = min(th, math.pi / 2)
            d = tilt @ Vector((math.sin(q) * math.sin(ph), -math.sin(q) * math.cos(ph), math.cos(q)))
            V.append(C + Vector((d.x * R.x, d.y * R.y, d.z * R.z)) + Vector((d.x, d.y, max(0, d.z))) * .008 - Vector((0, 0, max(0, th - math.pi / 2) * .13)))
            A['t'].append(.02); A['side'].append(1); A['rnd'].append(0)
    for i in range(n2):
        for k in range(n1):
            a, b = b0 + i * n1 + k, b0 + i * n1 + (k + 1) % n1; F.append((a, a + n1, b + n1, b))
    # ชั้นหลัง + ข้าง + บน   (จำนวน, มุมเริ่ม, th โคน, th ปลาย, กว้าง, ฟู, สะบัดปลาย)
    if not wavy:
        for cnt, a0, th0, th1, W, lift, flick in [
            (15, 50, 24, 139, .034, .018, .004), (15, 46, 16, 126, .036, .032, .016), (13, 40, 8, 108, .036, .046, .030), (11, 0, 2, 82, .034, .056, .036)]:
            for k in range(cnt):
                ph = math.radians(a0 + (360 - 2 * a0) * (k + .5) / cnt + J(5)); front = max(0, math.cos(ph))
                clump(V, F, A, path(ph, th0 + J(4), th1 + J(7) - 8 * front, lift + J(.006), flick + J(.010), J(.22)), W * (1 + J(.15)), .016, 0, rnd.random())
        ln = [134, 126, 120, 124, 115, 122, 126, 117, 121, 128, 135]; dr = [-9, 12, -7, 14, -12, 9, -14, 9, -10, 9, 7]
        for k in range(11):                                    # หน้าม้าหนาปรกคิ้วแบบภาพปก
            clump(V, F, A, path(math.radians(-62 + 12.4 * k + J(3)), 10 + J(3), ln[k] + J(2), .030 + J(.004), .004 + J(.004), math.radians(dr[k]), off=.014), .0285 * (1 + J(.12)), .009, 0, rnd.random())
        for k in range(8):
            clump(V, F, A, path(math.radians(-54 + 15.4 * k + J(4)), 4 + J(3), 104 + J(8), .046, .012 + J(.008), J(.25), off=.014), .027 * (1 + J(.15)), .009, 0, rnd.random())
        for a, d_ in ((25, 1.0), (-65, -.8), (165, .7)):       # ปอยชี้
            clump(V, F, A, path(math.radians(a), 2, 62, .07, .05, d_, off=.02), .010, .006, 0, rnd.random())
    else:
        for cnt, a0, th0, th1, W, lift, flick in [
(13, 52, 26, 127, .040, .020, .012), (14, 46, 18, 114, .042, .036, .034), (12, 38, 10, 96, .042, .052, .050), (9, 0, 2, 74, .040, .066, .050)]:
            for k in range(cnt):
                ph = math.radians(a0 + (360 - 2 * a0) * (k + .5) / cnt + J(8))
                clump(V, F, A, path(ph, th0 + J(5), th1 + J(9), lift + J(.012), flick + J(.016), J(.35), wave=.08 + J(.03), curl_ph=rnd.uniform(0, 6.3)), W * (1 + J(.18)), .019, 0, rnd.random())
        ln = [131, 122, 116, 121, 112, 118, 114, 121, 116, 124, 131]
        for k in range(11):
            clump(V, F, A, path(math.radians(-64 + 12.8 * k + J(4)), 10 + J(4), ln[k] + J(3), .042 + J(.006), .016 + J(.008), math.radians(15 + J(12)) * (1 if k > 3 else -1), wave=.09, off=.014, curl_ph=rnd.uniform(0, 6.3)), .034 * (1 + J(.15)), .012, 0, rnd.random())
        for k in range(8):
            clump(V, F, A, path(math.radians(-56 + 16 * k + J(5)), 4 + J(3), 92 + J(10), .062 + J(.008), .026 + J(.01), J(.5), wave=.08, off=.014, curl_ph=rnd.uniform(0, 6.3)), .036 * (1 + J(.15)), .013, 0, rnd.random())
    o = mesh_obj(f'{c}_Hair', V, F, hair_mat(c, CFG[c]['hair']), col=col)
    for k, v in A.items(): fattr(o, k, v)
    # shape key แกว่งผม: ปลายขยับมาก โคนนิ่ง
    o.shape_key_add(name='Basis'); t = np.array(A['t']); rr = np.array(A['rnd']); co = np.array([tuple(v) for v in V])
    amt = (t ** 1.7) * (.75 + .5 * rr)
    for nm, d in (('sway_x', (1, 0, .0)), ('sway_y', (0, 1, .0)), ('sway_z', (0, 0, 1))):
        k = o.shape_key_add(name=nm); k.value = 0; k.slider_min = -3; k.slider_max = 3
        k.data.foreach_set('co', (co + np.outer(amt, d) * .06).astype(np.float32).ravel())
    k = o.shape_key_add(name='flutter'); k.value = 0; k.slider_min = -3; k.slider_max = 3
    ph = rr * 6.28 + co[:, 2] * 25
    k.data.foreach_set('co', (co + np.stack([np.sin(ph), np.cos(ph * 1.3), np.sin(ph * .7) * .5], 1) * (amt * .02)[:, None]).astype(np.float32).ravel())
    return o


# ---------- ชุด ----------
def vgroup_all(o, bone, w=1.0):
    g = o.vertex_groups.new(name=bone); g.add(range(len(o.data.vertices)), w, 'REPLACE')


def copy_weights(dst, src, bvh_src=None):
    """ถ่ายน้ำหนักกระดูกจาก vertex ใกล้สุดของ mesh ต้นทาง"""
    from mathutils.kdtree import KDTree
    kd = KDTree(len(src.data.vertices))
    for v in src.data.vertices: kd.insert(v.co, v.index)
    kd.balance(); names = [g.name for g in src.vertex_groups]; grp = {}
    for v in dst.data.vertices:
        acc = {}; near = kd.find_n(v.co, 4); s = sum(1 / (d + 1e-4) for _, _, d in near)
        for _, i, d in near:
            for e in src.data.vertices[i].groups: acc[e.group] = acc.get(e.group, 0) + e.weight / (d + 1e-4) / s
        for gi, w in acc.items():
            if w > .01:
                nm = names[gi]
                if nm not in grp: grp[nm] = dst.vertex_groups.new(name=nm)
                grp[nm].add([v.index], w, 'REPLACE')


def rig(o, arm, sub=0, outline=.0022, solid=0):
    o.parent = arm; md = o.modifiers.new('Armature', 'ARMATURE'); md.object = arm
    if sub: s = o.modifiers.new('Sub', 'SUBSURF'); s.levels = s.render_levels = sub
    if solid:
        s = o.modifiers.new('Thick', 'SOLIDIFY'); s.thickness = solid; s.offset = -1
    if outline: add_outline(o, outline)


def split(o, keep, name, col):
    """แยก vertex ที่ใช้วัสดุใน keep ออกเป็น object ใหม่ (คง shape key/weight)"""
    d = o.copy(); d.data = o.data.copy(); d.name = name; col.objects.link(d)
    import bmesh
    on = [sum((o.data.corner_normals[l].vector for l in p.loop_indices), start=Vector()) for p in o.data.polygons]   # normal ต้นฉบับ ใช้โหวตทิศ
    bm = bmesh.new(); bm.from_mesh(d.data); ly = bm.faces.layers.float_vector.new('on')
    for f in bm.faces: f[ly] = on[f.index]
    idx = {i for i, m in enumerate(o.data.materials) if m.name.split('.')[0] in keep}
    bmesh.ops.delete(bm, geom=[f for f in bm.faces if f.material_index not in idx], context='FACES')
    order = sorted(idx)
    for f in bm.faces: f.material_index = order.index(f.material_index)
    if name.endswith(('Tops', 'Bottoms', 'Skin', 'Head')): bmesh.ops.remove_doubles(bm, verts=bm.verts, dist=1e-5)
    if name.endswith('Skin'):                                  # บางหน้าที่ฝ่ามือกลับด้าน ทำให้ normal หักล้างเป็นศูนย์ (เห็นเป็นรอยดำ)
        bmesh.ops.recalc_face_normals(bm, faces=bm.faces); seen = set()
        for f0 in bm.faces:
            if f0 in seen: continue
            isl, stk = [], [f0]; seen.add(f0)
            while stk:
                f = stk.pop(); isl.append(f)
                for e in f.edges:
                    for h in e.link_faces:
                        if h not in seen: seen.add(h); stk.append(h)
            if sum(f.normal.dot(f[ly]) * f.calc_area() for f in isl) < 0: bmesh.ops.reverse_faces(bm, faces=isl)
    bm.faces.layers.float_vector.remove(ly)
    bm.to_mesh(d.data); bm.free()
    if 'custom_normal' in d.data.attributes: d.data.attributes.remove(d.data.attributes['custom_normal'])   # normal เดิมบางหน้าเสีย
    names = [o.data.materials[i].name.split('.')[0] for i in order]
    mi = np.empty(len(d.data.polygons), np.int32); d.data.polygons.foreach_get('material_index', mi)
    d.data.materials.clear(); d.modifiers.clear(); d['mi'] = mi.tolist()
    return d, names


def build(c, col):
    cfg = CFG[c]; before = set(bpy.data.objects)
    bpy.ops.import_scene.gltf(filepath=f'{SRC}/{c}.glb')
    new = set(bpy.data.objects) - before
    arm = next(o for o in new if o.type == 'ARMATURE'); arm.name = c; arm.data.name = c
    if arm.animation_data: arm.animation_data_clear()
    for b in arm.pose.bones: b.matrix_basis.identity(); b.custom_shape = None; b.rotation_mode = 'QUATERNION'
    body = next(o for o in new if o.name.startswith('Body')); face = next(o for o in new if o.name.startswith('Face'))
    for x in list(arm.users_collection): x.objects.unlink(arm)
    col.objects.link(arm)
    B = {b.name[6:]: b.head_local.copy() for b in arm.data.bones if b.name.startswith('J_Bip_')}
    skin, _ = split(body, ['body', 'shoes'], c + '_Skin', col); tops, _ = split(body, ['tops'], c + '_Tops', col)
    bot, _ = split(body, ['bottoms'], c + '_Bottoms', col)
    head, _ = split(face, ['face'], c + '_Head', col)
    parts, pn = split(face, ['eyewhite', 'iris', 'highlight', 'mouth', 'eyeline', 'eyelash', 'brow'], c + '_FaceParts', col)
    skinsh = (.80, .56, .60)
    skin.data.materials.append(tex_mat(c, 'body', rim=.25, tint=cfg['skin'], shadow=skinsh)); skin.data.materials.append(tex_mat(c, 'shoes', rim=.3))
    head.data.materials.append(tex_mat(c, 'face', rim=.0, tint=cfg['skin'], shadow=skinsh))
    for n in pn:
        parts.data.materials.append(tex_mat(c, n, alpha=n not in ('eyewhite', 'mouth'), unlit=True, gain={'eyewhite': .86, 'iris': 1.15, 'highlight': 1.6, 'mouth': .9}.get(n, .8),
                                            tint=(.30, .26, .34) if n in ('brow', 'eyeline', 'eyelash') else None))
    tops.data.materials.append(tex_mat(c, 'tops', rim=.22, tint=(.97, .97, 1), shadow=(.60, .57, .80)))
    bot.data.materials.append(tex_mat(c, 'bottoms', rim=.25, tint=(1.5, 1.45, 1.6)))
    # หน้า: normal แบบทรงกลมให้ขอบเงาสะอาด
    hc = B['C_Head'] + Vector((0, .0, .07))
    N = []
    for v in head.data.vertices:
        s = (v.co - hc); s.z *= .55; N.append(tuple((v.normal * .25 + s.normalized() * .75).normalized()))
    head.data.normals_split_custom_set_from_vertices(N)

    # --- เสื้อ: แขนบาน พองเหนือเข็มขัด รอยยับ ---
    T = tops.data; T.calc_loop_triangles()
    zb = min(v.co.z for v in T.vertices); ua, la = B['L_UpperArm'], B['L_LowerArm']
    for v in T.vertices:
        p = v.co; ax = abs(p.x)
        if ax > ua.x + .02:                                                # แขนเสื้อ
            k = min(1, (ax - ua.x - .02) / .16); cz = ua.z; cy = ua.y
            p.z = cz + (p.z - cz) * (1 + .26 * k) - .012 * k; p.y = cy + (p.y - cy) * (1 + .24 * k)
        else:
            k = max(0, 1 - abs(p.z - (zb + .075)) / .075)                  # พองเหนือเอว
            a = math.atan2(p.x, -p.y); f = k * k * (.020 + .008 * math.sin(a * 7) + .006 * math.sin(a * 13 + 1))
            p += Vector((p.x, p.y + .01, 0)).normalized() * f
            if .1 < (p.z - zb) < .33: p += v.normal * .005 * noise.noise(Vector((p.x * 9, p.y * 9, p.z * 22)))
    # --- กางเกง: ขาบาน ปลายหนา ---
    zt = max(v.co.z for v in bot.data.vertices); zl = min(v.co.z for v in bot.data.vertices)
    for v in bot.data.vertices:
        p = v.co; k = max(0, (zt - .20 - p.z) / (zt - .20 - zl)); s = B['L_UpperLeg'].x * (1 if p.x > 0 else -1)
        if abs(p.x) > .012 or k > .2:
            p.x = s + (p.x - s) * (1 + .16 * k); p.y = (p.y) * (1 + .15 * k)
            p += v.normal * k * .006 * math.sin(math.atan2(p.x - s, p.y) * 5)

    bv = {o.name: BVHTree.FromPolygons([v.co.copy() for v in o.data.vertices], [tuple(q.vertices) for q in o.data.polygons]) for o in (tops, bot, skin)}
    def ray(bvh, orig, d, out=.006):
        """ยิงจากนอกเข้าใน คืนจุดบนผิว + offset"""
        far = orig + d * .6; h = bvh.ray_cast(far, -d, .75)
        return h[0] + d * out if h[0] is not None else None
    tb, bb, sb = bv[tops.name], bv[bot.name], bv[skin.name]
    extra = []
    # --- เข็มขัด 3D + หัวเข็มขัด ---
    zbel = zt - .034; cen = Vector((0, 0, zbel)); V, F = [], []; n = 40; last = None
    for i in range(n):
        a = 2 * math.pi * i / n; d = Vector((math.sin(a), -math.cos(a), 0)); h = ray(bb, cen, d, .001); h = h or last; last = h
        for z, o_ in ((-.021, 0), (-.021, .005), (.021, .005), (.021, 0)): V.append(Vector((h.x, h.y, zbel + z)) + d * o_)
    for i in range(n):
        for k in range(4): F.append((i * 4 + k, ((i + 1) % n) * 4 + k, ((i + 1) % n) * 4 + (k + 1) % 4, i * 4 + (k + 1) % 4))
    belt = mesh_obj(c + '_Belt', V, F, flat_mat(c + '_belt', cfg['belt'], rim=.3), col=col, smooth=False); vgroup_all(belt, 'J_Bip_C_Hips'); rig(belt, arm, outline=.0018)
    f0 = V[0]; metal = flat_mat(c + '_metal', (.62, .60, .66), rim=.8)
    def frame(w, h, t, y, zc, xc=0):
        v, f = [], []
        for yy in (y, y - .006):
            for x, z in ((-w, -h), (w, -h), (w, h), (-w, h)): v.append((xc + x, yy, zc + z))
            for x, z in ((-w + t, -h + t), (w - t, -h + t), (w - t, h - t), (-w + t, h - t)): v.append((xc + x, yy, zc + z))
        for k in range(4):
            j = (k + 1) % 4; f += [(8 + k, 8 + j, 12 + j, 12 + k), (k, j, 8 + j, 8 + k), (4 + k, 12 + k, 12 + j, 4 + j)]
        return v, f
    v, f = frame(.031, .026, .008, f0.y - .009, zbel); b2 = len(v)
    v += [(x, y, z + zbel) for y in (f0.y - .013, f0.y - .017) for x, z in ((-.024, -.003), (.018, -.003), (.018, .003), (-.024, .003))]; f += [(b2 + 4, b2 + 5, b2 + 6, b2 + 7), (b2, b2 + 1, b2 + 5, b2 + 4), (b2 + 3, b2 + 7, b2 + 6, b2 + 2)]
    bk = mesh_obj(c + '_Buckle', v, f, metal, col=col, smooth=False); vgroup_all(bk, 'J_Bip_C_Hips'); rig(bk, arm, outline=.0012)
    # --- เข็มกลัดคริสตัล (อกซ้าย) ---
    bp = ray(tb, Vector((.066, 0, B['C_UpperChest'].z + .025)), Vector((0, -1, 0)), .004); V, F = [], []; k = 12
    for ring, (r1, r2, y) in enumerate(((.030, .021, 0), (.030, .021, -.006), (.022, .016, -.010))):
        for i in range(k):
            a = 2 * math.pi * i / k; r = r1 if i % 2 == 0 else r2
            V.append(bp + Vector((math.sin(a) * r * .86, y, math.cos(a) * r * 1.12)))
    for r in range(2):
        for i in range(k): j = (i + 1) % k; F.append((r * k + i, r * k + j, (r + 1) * k + j, (r + 1) * k + i))
    F.append(tuple(range(2 * k, 3 * k)))
    fr_ = mesh_obj(c + '_BadgeFrame', V, F, flat_mat(c + '_badge', tuple(.35 + .45 * x for x in cfg['glow']), rim=.8), col=col, smooth=False)
    V, F = [], []
    for y, r in ((-.009, .017), (-.019, .009)):
        for i in range(6): a = math.pi / 3 * i; V.append(bp + Vector((math.sin(a) * r * .85, y, math.cos(a) * r * 1.25)))
    for i in range(6): j = (i + 1) % 6; F.append((i, j, 6 + j, 6 + i))
    F.append(tuple(range(6, 12)))
    gm = bpy.data.materials.new(c + '_gem'); g = G(nodes(gm)); ge = g.n('ShaderNodeNewGeometry'); pw = g.n('ShaderNodeValue', name='power'); pw.outputs[0].default_value = 1
    fac = g.math('MULTIPLY_ADD', g.vmath('DOT_PRODUCT', ge.outputs['Normal'], (.5, -.4, .75), 1), .5, .5)
    g.out(g.emit(g.mix(fac, tuple(x * .5 for x in cfg['glow']), tuple(.55 + .5 * x for x in cfg['glow'])), g.math('MULTIPLY', pw.outputs[0], 1.3)))
    gem = mesh_obj(c + '_Gem', V, F, gm, col=col, smooth=False)
    for o in (fr_, gem): vgroup_all(o, 'J_Bip_C_UpperChest'); rig(o, arm, outline=.0012 if o is fr_ else 0)
    # --- ผ้าพันแขน + เส้นพลัง ---
    wm, gm2 = flat_mat(c + '_wrap', (.022, .02, .03), rim=.45), glow_mat(c + '_wrapglow', cfg['glow'], 2.2)
    for sd in 'LR':
        e, h = B[sd + '_LowerArm'], B[sd + '_Hand']; ax = (h - e).normalized(); up = Vector((0, 0, 1)); sidev = ax.cross(up).normalized(); up = sidev.cross(ax)
        V, F, GV, GF = [], [], [], []; K = 18; bands = 7 if c == 'pakpong' else 6
        for bi in range(bands):
            s0 = .50 + .42 * bi / (bands - 1); tl = (.010 if bi % 2 else -.010); w = .0165; b0 = len(V)
            for i in range(K):
                a = 2 * math.pi * i / K; d = up * math.cos(a) + sidev * math.sin(a); o_ = e.lerp(h, s0) + ax * tl * math.sin(a + bi)
                hit = sb.ray_cast(o_ + d * .12, -d, .12)
                rad = (hit[0] - o_).length if hit[0] is not None else .03
                for x, r in ((-w, .001), (-w * .7, .0065), (w * .7, .0085), (w, .002)): V.append(o_ + ax * x + d * (rad + r))
                if bi % 2 == 0:
                    for x, r in ((w * .85, .0075), (w * 1.12, .0085)): GV.append(o_ + ax * x + d * (rad + r))
            for i in range(K):
                j = (i + 1) % K
                for k in range(3): F.append((b0 + i * 4 + k, b0 + i * 4 + k + 1, b0 + j * 4 + k + 1, b0 + j * 4 + k))
                if bi % 2 == 0: g0 = len(GV) - 2 * K; GF.append((g0 + i * 2, g0 + i * 2 + 1, g0 + j * 2 + 1, g0 + j * 2))
        w1 = mesh_obj(f'{c}_Wrap{sd}', V, F, wm, col=col); w2 = mesh_obj(f'{c}_WrapGlow{sd}', GV, GF, gm2, col=col)
        for o in (w1, w2): vgroup_all(o, f'J_Bip_{sd}_LowerArm'); rig(o, arm, outline=.0018 if o is w1 else 0)

    # --- ผม ---
    hv = [v.co for v in head.data.vertices] + [v.co for v in skin.data.vertices if v.co.z > B['C_Head'].z + .03 and abs(v.co.x) < .12]
    xs = [v.x for v in hv if v.z > B['C_Head'].z + .13]; ys = [v.y for v in hv if v.z > B['C_Head'].z + .10]; zm = max(v.z for v in hv)
    R = Vector(((max(xs) - min(xs)) / 2 + .004, (max(ys) - min(ys)) / 2 + .004, 0)); C = Vector((0, (max(ys) + min(ys)) / 2, B['C_Head'].z + .125)); R.z = zm - C.z + .004
    print(c, 'skull', C, R, 'zm', zm)
    hair = build_hair(c, C, R, col); vgroup_all(hair, 'J_Bip_C_Head'); rig(hair, arm, outline=.0018)
    for o, s, so in ((skin, 1, 0), (tops, 1, .004), (bot, 1, .006), (head, 1, 0), (parts, 0, 0)):
        rig(o, arm, sub=s, solid=so, outline=0 if o is parts else .0020)
        o.data.shade_smooth(); o.data.polygons.foreach_set('material_index', np.array(o['mi'], np.int32)); del o['mi']
    for o in new - {arm}: bpy.data.objects.remove(o)
    return arm


if __name__ == '__main__':
    bpy.ops.wm.read_factory_settings(use_empty=True)
    for i, c in enumerate(('pakpong', 'min')): build(c, coll('CH_' + c))
    for a in list(bpy.data.actions): bpy.data.actions.remove(a)
    for _ in range(3): bpy.ops.outliner.orphans_purge(do_recursive=True)
    bpy.ops.wm.save_as_mainfile(filepath=f'{WORK}/chars.blend')
