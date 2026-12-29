"""ดาดฟ้าโรงเรียนยามเย็น: พื้น ราวกันตก อาคารเรียน ธงชาติ เส้นขอบฟ้ากรุงเทพ ท้องฟ้าวาดมือแบบอนิเมะ"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import random


def fbm(x, y, seed, octv=6):
    r = np.random.default_rng(seed); out = 0; amp = 1; tot = 0
    for o in range(octv):
        L = r.random((256, 256)); xi, yi = np.floor(x).astype(int), np.floor(y).astype(int); fx, fy = x - xi, y - yi
        fx, fy = fx * fx * (3 - 2 * fx), fy * fy * (3 - 2 * fy); g = lambda i, j: L[(yi + j) % 256, (xi + i) % 256]
        out = out + amp * ((g(0, 0) * (1 - fx) + g(1, 0) * fx) * (1 - fy) + (g(0, 1) * (1 - fx) + g(1, 1) * fx) * fy); tot += amp; amp *= .5; x = x * 2.03 + 11; y = y * 2.03 + 7
    return out / tot


def sky_image(path):
    W, H = 4096, 2048; u = (np.arange(W) + .5) / W; v = (np.arange(H) + .5) / H
    el = (v - .5) * np.pi; az = (u - .5) * 2 * np.pi
    AZ, EL = np.meshgrid(az, el); dx, dy, dz = np.cos(EL) * np.cos(AZ), np.cos(EL) * np.sin(AZ), np.sin(EL)
    S = -np.array(SUN_DIR); S[2] = .13; S /= np.linalg.norm(S); sd = dx * S[0] + dy * S[1] + dz * S[2]
    stops = [(-.2, (.96, .55, .33)), (.0, (1., .66, .36)), (.10, (.99, .53, .36)), (.24, (.80, .38, .42)), (.42, (.46, .28, .47)), (.70, (.20, .17, .38)), (1.0, (.10, .10, .27))]
    zz = [s[0] for s in stops]; img = np.stack([np.interp(dz, zz, [s[1][k] for s in stops]) for k in range(3)], -1)
    glow = np.clip(sd, 0, 1)[..., None]; img += glow ** 6 * np.array([.30, .17, .02]) + glow ** 60 * np.array([.5, .35, .15])
    h = np.maximum(dz, 0) + .13; X, Y = dx / h, dy / h
    warp = fbm(X * .5 + 40, Y * .5 + 40, 3, 3) * 1.6
    def cover(ox, oy, sc): return fbm(X * sc + warp + 60 + ox, Y * sc * 1.5 + warp + 60 + oy, 5)
    d = cover(0, 0, .75); d2 = cover(S[0] * .22, S[1] * .33, .75)
    sm = lambda a, e, w: np.clip((a - e) / w, 0, 1) ** 2 * (3 - 2 * np.clip((a - e) / w, 0, 1))
    m = sm(d, .53, .035) * np.clip((dz - .015) / .08, 0, 1); lit = sm(d - d2, .004, .02); core = sm(d, .62, .03)
    base = np.array([.42, .25, .43]); hi = np.array([1.0, .62, .42]); deep = np.array([.27, .19, .38])
    cl = base * (1 - core[..., None]) + deep * core[..., None]; cl = cl * (1 - lit[..., None] * .9) + hi * lit[..., None] * .9
    cl = cl * .85 + img * .15 + glow ** 8 * np.array([.25, .12, .0]); img = img * (1 - m[..., None]) + cl * m[..., None]
    img = np.where((sd > .9992)[..., None], np.array([1.0, .96, .80]), img)
    im = bpy.data.images.new('sky', W, H); px = np.ones((H, W, 4), np.float32); px[..., :3] = np.clip(img, 0, 1)
    im.pixels.foreach_set(px.ravel()); im.filepath_raw = path; im.file_format = 'PNG'; im.save(); return im


def world():
    w = bpy.data.worlds.new('sky'); bpy.context.scene.world = w; w.use_nodes = True; nt = w.node_tree; nt.nodes.clear(); g = G(nt)
    p = f'{WORK}/sky.png'; im = bpy.data.images.load(p) if os.path.exists(p) else sky_image(p)
    t = g.n('ShaderNodeTexEnvironment'); t.image = im
    b = g.n('ShaderNodeBackground'); g.nt.links.new(t.outputs[0], b.inputs[0]); g.set(b.inputs[1], g.n('ShaderNodeLightPath').outputs['Is Camera Ray'])
    o = g.n('ShaderNodeOutputWorld'); g.nt.links.new(b.outputs[0], o.inputs[0]); w.cycles.sampling_method = 'NONE'


class MB:
    """รวมกล่อง/ทรงกระบอกหลายชิ้นเป็น mesh เดียว"""
    def __init__(s): s.v, s.f = [], []
    def box(s, c, d, rz=0):
        b = len(s.v); R = Matrix.Rotation(rz, 3, 'Z')
        for x, y, z in ((-1, -1, -1), (1, -1, -1), (1, 1, -1), (-1, 1, -1), (-1, -1, 1), (1, -1, 1), (1, 1, 1), (-1, 1, 1)): s.v.append(Vector(c) + R @ Vector((x * d[0] / 2, y * d[1] / 2, z * d[2] / 2)))
        s.f += [tuple(b + i for i in q) for q in ((0, 3, 2, 1), (4, 5, 6, 7), (0, 1, 5, 4), (1, 2, 6, 5), (2, 3, 7, 6), (3, 0, 4, 7))]
    def cyl(s, a, b_, r, n=10, r2=None):
        a, b_ = Vector(a), Vector(b_); d = (b_ - a).normalized(); u = d.orthogonal().normalized(); w = d.cross(u); b = len(s.v); r2 = r if r2 is None else r2
        for p, q in ((a, r), (b_, r2)):
            for i in range(n): t = 2 * math.pi * i / n; s.v.append(p + (u * math.cos(t) + w * math.sin(t)) * q)
        for i in range(n): j = (i + 1) % n; s.f.append((b + i, b + j, b + n + j, b + n + i))
        s.f += [tuple(b + n + i for i in range(n)), tuple(b + i for i in range(n))[::-1]]
    def obj(s, name, mat, col, ol=0, smooth=False):
        o = mesh_obj(name, s.v, s.f, mat, smooth=smooth, col=col)
        if ol: add_outline(o, ol)
        return o


def env_mat(name, col, rim=.0, noise_=.0, shadow=(.44, .37, .60)):
    m = bpy.data.materials.new(name); g = G(nodes(m)); c = col
    if noise_:
        n = g.n('ShaderNodeTexNoise'); n.inputs['Scale'].default_value = .9; n.inputs['Detail'].default_value = 5; co = g.n('ShaderNodeNewGeometry').outputs['Position']; g.set(n.inputs['Vector'], co)
        c = g.mix(g.step(n.outputs[0], .56, .02), col, tuple(x * (1 - noise_) for x in col))
    g.out(cel(g, c, rim=rim, shadow=shadow)); return m


def haze(g, col, near, far, hz=(.90, .36, .22), mx=.9):
    d = g.n('ShaderNodeCameraData').outputs['View Distance']
    f = g.math('MULTIPLY', g.math('DIVIDE', g.math('SUBTRACT', d, near), far - near, clamp=True), mx)
    return g.mix(f, col, hz)


def build():
    col = coll('STAGE'); rnd = random.Random(3); world()
    X, Y = 15, 10
    # พื้น
    m = bpy.data.materials.new('floor'); g = G(nodes(m)); pos = g.n('ShaderNodeNewGeometry').outputs['Position']
    br = g.n('ShaderNodeTexBrick', offset=0); g.set(br.inputs['Vector'], pos); br.inputs['Scale'].default_value = 1; br.inputs['Mortar Size'].default_value = .012; br.inputs['Brick Width'].default_value = 1.5; br.inputs['Row Height'].default_value = 1.5; br.inputs['Mortar Smooth'].default_value = 0
    br.inputs['Color1'].default_value = (.215, .195, .215, 1); br.inputs['Color2'].default_value = (.19, .172, .195, 1); br.inputs['Mortar'].default_value = (.085, .075, .095, 1)
    n = g.n('ShaderNodeTexNoise'); g.set(n.inputs['Vector'], pos); n.inputs['Scale'].default_value = .8; n.inputs['Detail'].default_value = 6; n.inputs['Roughness'].default_value = .62
    c = g.mix(g.math('MULTIPLY', g.step(n.outputs[0], .57, .015), .28), br.outputs[0], (.10, .09, .115))
    n2 = g.n('ShaderNodeTexNoise'); g.set(n2.inputs['Vector'], pos); n2.inputs['Scale'].default_value = 5; n2.inputs['Detail'].default_value = 3
    c = g.mix(g.math('MULTIPLY', g.step(n2.outputs[0], .64, .01), .25), c, (.33, .29, .28))
    g.out(cel(g, c, shadow=(.42, .35, .60))); mesh_obj('Floor', [(-X, -Y, 0), (X, -Y, 0), (X, Y, 0), (-X, Y, 0)], [(0, 1, 2, 3)], m, col=col)
    conc = env_mat('concrete', (.36, .33, .34), noise_=.16); white = env_mat('white', (.50, .47, .47), noise_=.08); metal = env_mat('rail', (.46, .44, .47), rim=.5); dark = env_mat('dark', (.13, .13, .17)); red = env_mat('red', (.62, .14, .12)); blue = env_mat('tank', (.09, .17, .36), rim=.5)
    P = MB(); R = MB()
    for sx, sy, lx, ly in ((0, Y, 2 * X, .3), (0, -Y, 2 * X, .3), (X, 0, .3, 2 * Y), (-X, 0, .3, 2 * Y)):
        P.box((sx, sy, .25), (lx, ly, .5)); P.box((sx, sy, .53), (lx + .1, ly + .1, .07))
        for z in (.85, 1.12): R.cyl((sx - (lx / 2 if ly < 1 else 0), sy - (ly / 2 if lx < 1 else 0), z), (sx + (lx / 2 if ly < 1 else 0), sy + (ly / 2 if lx < 1 else 0), z), .028, 8)
        k = int(max(lx, ly) / 1.5)
        for i in range(k + 1): t = i / k - .5; R.cyl((sx + (t * lx if ly < 1 else 0), sy + (t * ly if lx < 1 else 0), .5), (sx + (t * lx if ly < 1 else 0), sy + (t * ly if lx < 1 else 0), 1.14), .022, 6)
    P.obj('Parapet', conc, col, .012); R.obj('Rail', metal, col, .006)
    # ห้องบันได ถังน้ำ แอร์ ท่อ
    H = MB(); H.box((-10.5, 7.2, 1.45), (4.6, 3.6, 2.9)); H.box((-10.5, 7.2, 2.98), (5.1, 4.1, .18)); H.obj('Hut', white, col, .014)
    D = MB(); D.box((-9.4, 5.36, 1.05), (1.0, .08, 2.1)); D.box((-11.5, 5.36, 1.75), (1.1, .08, .7)); D.obj('Door', dark, col, .01)
    S = MB(); S.box((-9.4, 5.34, 2.35), (.7, .06, .22)); S.obj('Sign', red, col)
    T = MB()
    for x in (8.6, 10.7, 12.8): T.cyl((x, 7.6, .55), (x, 7.6, 2.5), .92, 28); T.cyl((x, 7.6, 2.5), (x, 7.6, 2.8), .92, 28, .35)
    T.obj('Tanks', blue, col, .014); B = MB(); B.box((10.7, 7.6, .4), (6.4, 2.0, .3))
    for x in (8.2, 10.7, 13.2):
        for y in (6.9, 8.3): B.box((x, y, .15), (.25, .25, .3))
    for x in (-5, -3.4): B.box((x, 8.7, .55), (1.1, .6, .8))
    B.box((3, 8.9, .42), (2.2, .5, .08)); B.box((2.2, 8.9, .2), (.1, .45, .4)); B.box((3.8, 8.9, .2), (.1, .45, .4)); B.obj('Props', conc, col, .01)
    A = MB(); [A.cyl((x - .15, 8.38, .58), (x - .15, 8.36, .58), .30, 20) for x in (-5, -3.4)]; A.obj('Fans', dark, col)
    PP = MB(); PP.cyl((-8, 9.4, .22), (14, 9.4, .22), .07, 10); PP.cyl((-8, 9.4, .22), (-8, 9.4, 1.5), .07, 10); PP.obj('Pipes', metal, col, .006)
    # อาคารเรียนฝั่งตรงข้าม
    win = bpy.data.materials.new('schoolwin'); g = G(nodes(win)); r = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); po = g.n('ShaderNodeNewGeometry').outputs['Position']; sn = g.vmath('SNAP', po, (1.7, 50, 3.4)); g.set(r.inputs[0], sn)
    c = g.mix(g.step(r.outputs[0], .62, .01), (.05, .05, .11), (1.0, .62, .25)); z = g.n('ShaderNodeSeparateXYZ'); g.set(z.inputs[0], po)
    c = g.mix(g.math('MULTIPLY', g.step(g.math('FRACT', g.math('MULTIPLY', g.math('ADD', z.outputs[0], z.outputs[2]), .11)), .82, .01), .25), c, (.8, .45, .36)); g.out(g.emit(haze(g, c, 25, 110, mx=.35)))
    wall = bpy.data.materials.new('schoolwall'); g = G(nodes(wall)); g.out(cel(g, haze(g, (.50, .44, .44), 25, 110, mx=.30), shadow=(.46, .38, .60)))
    W_, N_ = MB(), MB(); yb = 34
    W_.box((0, yb + 5, -2), (74, 10, 22)); W_.box((0, yb - .3, 9.3), (76, 1.6, .7)); W_.box((-42, 18, -3), (10, 42, 20)); W_.box((42, 18, -3), (10, 42, 20))
    for fl in range(5):
        zc = -9 + 3.7 * fl; W_.box((0, yb - .4, zc - 1.6), (74, 1.2, .35))
        for i in range(30):
            x = -36 + 2.45 * i + .5
            if abs(x) > 8: N_.box((x, yb - .02, zc + .1), (1.75, .1, 1.9))
        for s in (-1, 1):
            for i in range(14): N_.box((s * 36.98, 1 + 2.6 * i, zc + .1), (.1, 1.75, 1.9))
    for i in range(16): W_.box((-36.8 + 4.9 * i, yb - .3, -2), (.5, .9, 22))
    W_.box((0, yb - 1.2, 0), (15, 3, 24)); b = len(W_.v); W_.v += [Vector(p) for p in ((-8.2, yb - 2.8, 12), (8.2, yb - 2.8, 12), (0, yb - 2.8, 15.6), (-8.2, yb + 3, 12), (8.2, yb + 3, 12), (0, yb + 3, 15.6))]; W_.f += [(b, b + 1, b + 2), (b + 3, b + 5, b + 4), (b, b + 2, b + 5, b + 3), (b + 1, b + 4, b + 5, b + 2), (b, b + 3, b + 4, b + 1)]
    for fl in range(4):
        for i in range(5): N_.box((-5.2 + 2.6 * i, yb - 2.72, -8 + 3.9 * fl), (2.0, .1, 3.0))
    W_.obj('School', wall, col, .05); N_.obj('SchoolWin', win, col)
    dz = Vector((0, 0, -6.5))
    for o_ in ('School', 'SchoolWin'): bpy.data.objects[o_].location = dz
    gold = env_mat('gold', (.95, .66, .22), rim=.6); E_ = MB(); E_.cyl((0, yb - 2.95, 13.3), (0, yb - 2.8, 13.3), .95, 8); E_.cyl((0, yb - 3.05, 13.3), (0, yb - 2.9, 13.3), .55, 6); E_.obj('Emblem', gold, col, .03).location = dz
    F_ = MB(); F_.cyl((0, yb, 15), (0, yb, 23.5), .09, 8); F_.obj('Pole', metal, col, .02).location = dz
    # ธงชาติไทย โบกด้วย Wave modifier
    nx, ny = 24, 12; v = [(i / nx * 6, 0, j / ny * 4) for j in range(ny + 1) for i in range(nx + 1)]; f = [(j * (nx + 1) + i, j * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i + 1, (j + 1) * (nx + 1) + i) for j in range(ny) for i in range(nx)]
    fm = bpy.data.materials.new('flag'); g = G(nodes(fm)); a = g.attr('h'); c = g.mix(g.step(a, 1 / 6, .003), (.80, .10, .14), (.95, .92, .92)); c = g.mix(g.step(a, 2 / 6, .003), c, (.10, .12, .40)); g.out(cel(g, c, shadow=(.6, .5, .7)))
    fl = mesh_obj('ThaiFlag', v, f, fm, col=col); fattr(fl, 'h', [abs(p[2] / 4 - .5) * -1 + .5 for p in v]); fl.location = (0.1, yb, 12.8)
    wv = fl.modifiers.new('Wave', 'WAVE'); wv.use_y = False; wv.use_normal = True; wv.height = .55; wv.width = 1.6; wv.narrowness = 1; wv.speed = .13; wv.time_offset = -200; vg = fl.vertex_groups.new(name='w'); [vg.add([i], min(1, p[0] / 2.5), 'REPLACE') for i, p in enumerate(v)]; wv.vertex_group = 'w'
    # เมือง
    cm = bpy.data.materials.new('city'); g = G(nodes(cm)); geo = g.n('ShaderNodeNewGeometry'); po = geo.outputs['Position']; no = geo.outputs['Normal']
    s = g.n('ShaderNodeSeparateXYZ'); g.set(s.inputs[0], po); nn = g.n('ShaderNodeSeparateXYZ'); g.set(nn.inputs[0], no); hor = g.math('ADD', g.math('MULTIPLY', s.outputs[0], g.math('ABSOLUTE', nn.outputs[1])), g.math('MULTIPLY', s.outputs[1], g.math('ABSOLUTE', nn.outputs[0])))
    uw, vw = g.math('DIVIDE', hor, 2.6), g.math('DIVIDE', s.outputs[2], 3.2); inw = g.math('MULTIPLY', g.math('LESS_THAN', g.math('FRACT', uw), .62), g.math('LESS_THAN', g.math('FRACT', vw), .55)); inw = g.math('MULTIPLY', inw, g.math('LESS_THAN', g.math('ABSOLUTE', nn.outputs[2]), .5))
    cv = g.n('ShaderNodeCombineXYZ'); g.set(cv.inputs[0], g.math('FLOOR', uw)); g.set(cv.inputs[1], g.math('FLOOR', vw)); wn = g.n('ShaderNodeTexWhiteNoise', noise_dimensions='3D'); g.set(wn.inputs[0], cv.outputs[0])
    L = g.step(g.vmath('DOT_PRODUCT', no, tuple(-SUN_DIR), 1), .15, .02); tone = g.attr('tone'); b_ = g.mix(tone, (.16, .11, .21), (.21, .14, .22)); b_ = g.mix(L, b_, g.mix(tone, (.56, .29, .22), (.44, .24, .23)))
    c = g.mix(inw, b_, g.mix(g.step(wn.outputs[0], .72, .01), g.mix(.5, b_, (.09, .06, .15)), (1.0, .66, .30))); g.out(g.emit(haze(g, c, 45, 330, mx=.82)))
    C = MB(); tone = []; zg = -26
    def tower(x, y, w, d, h, rz=0):
        a = len(C.v); C.box((x, y, zg + h / 2), (w, d, h), rz); 
        if rnd.random() < .5: C.box((x, y, zg + h + 1.2), (w * .5, d * .5, 2.4), rz)
        if rnd.random() < .22: C.cyl((x, y, zg + h), (x, y, zg + h + 11), .28, 5, .05)
        t = rnd.random(); tone.extend([t] * (len(C.v) - a))
    for i in range(250):
        a = rnd.uniform(0, 2 * math.pi); r = 62 + 260 * rnd.random() ** .8; h = rnd.uniform(12, 34) if rnd.random() < .66 else rnd.uniform(34, 50 + r * .20)
        x, y = r * math.cos(a), r * math.sin(a)
        if abs(x) < 52 and -8 < y < 52: continue
        tower(x, y, rnd.uniform(7, 17), rnd.uniform(7, 17), h, rnd.choice((0, 0, .3, -.4)))
    a = len(C.v)
    for k, (w, h) in enumerate(((22, 52), (17, 76), (12, 98), (7, 110))): C.box((-95, 170, zg + h / 2), (w, w, h))        # ตึกขั้นบันไดทรงใบหยก
    C.cyl((-95, 170, zg + 110), (-95, 170, zg + 134), .8, 6, .1)
    for lv in range(30):                                                                                            # ตึกพิกเซลทรงมหานคร
        for i in range(4):
            for j in range(4):
                if 6 < lv < 28 and (i in (0, 3) or j in (0, 3)) and (math.sin(math.atan2(j - 1.5, i - 1.5) * 1 + lv * .42) > .55): continue
                if 0 < i < 3 and 0 < j < 3 and lv % 30: continue
                C.box((88 + i * 5, 150 + j * 5, zg + 2.3 + lv * 4.6), (5, 5, 4.6))
        C.box((95.5, 157.5, zg + 2.3 + lv * 4.6), (10, 10, 4.6))
    tone += [.5] * (len(C.v) - a); o = C.obj('City', cm, col); fattr(o, 'tone', tone)
    pr = MB()                                                                                                       # พระปรางค์ริมแม่น้ำ
    for cx, cy, sc in ((-30, 135, 1), (-42, 135, .45), (-18, 135, .45)):
        zz, rr = zg, 11 * sc
        for k in range(11): pr.cyl((cx, cy, zz), (cx, cy, zz + 5.4 * sc), rr, 12, rr * .86); zz += 5.4 * sc; rr *= .80 if k < 5 else .86
        pr.cyl((cx, cy, zz), (cx, cy, zz + 6 * sc), rr * .7, 8, .05)
    pm = bpy.data.materials.new('prang'); g = G(nodes(pm)); L = g.step(g.vmath('DOT_PRODUCT', g.n('ShaderNodeNewGeometry').outputs['Normal'], tuple(-SUN_DIR), 1), .2, .02); g.out(g.emit(haze(g, g.mix(L, (.2, .13, .2), (.7, .38, .22)), 45, 330, mx=.75))); pr.obj('Prang', pm, col)
    gm = bpy.data.materials.new('haze'); g = G(nodes(gm)); g.out(g.emit(haze(g, (.16, .11, .19), 30, 260, mx=1))); mesh_obj('Ground', [(-900, -900, zg), (900, -900, zg), (900, 900, zg), (-900, 900, zg)], [(0, 1, 2, 3)], gm, col=col)
    for o in col.objects:
        if o.name in ('City', 'Prang', 'Ground', 'SchoolWin'): o.visible_shadow = False
    return col


if __name__ == '__main__':
    from preview import *
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/chars.blend'); sc = setup(960, 540, 6); sun(); build()
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam; cam.data.clip_end = 2000
    a, b = bpy.data.objects['pakpong'], bpy.data.objects['min']; a.location.x = -2; b.location.x = 2; a.rotation_mode = b.rotation_mode = 'XYZ'; a.rotation_euler.z = math.pi / 2; b.rotation_euler.z = -math.pi / 2
    import time
    for i, (l, t, f) in enumerate([((0, -8, 1.5), (0, 0, 1.6), 30), ((-7, -7, 5), (0, 2, 1.2), 24), ((5.5, -2.5, 1.0), (-2, 0, 1.5), 28), ((-5, -2.2, 1.5), (2, .5, 1.5), 28)]):
        cam_to(cam, l, t, f); sc.render.filepath = f'{WORK}/st{i}.png'; t0 = time.time(); bpy.ops.render.render(write_still=True); print('t', time.time() - t0)
