"""ของใช้ร่วม: path, วัสดุเซลเชด, เส้นขอบ, ตัวช่วยสร้าง mesh"""
import os, math
import bpy, numpy as np
from mathutils import Vector, Matrix

WORK = os.environ.get('AKP_WORK', '/tmp/akp')          # ที่เก็บไฟล์ระหว่างทาง (glb/tex/sfx ที่แกะจากเกม)
SRC = os.path.join(WORK, 'src')
FPS = 24

SHADOW = (0.50, 0.42, 0.66)      # สีเงาม่วงยามเย็น
SUN_COL = (1.0, 0.80, 0.60)
SUN_DIR = Vector((0.70, 0.30, -0.50)).normalized()   # ทิศที่แสงวิ่งไป
SUN_E = 5.6                                          # ชดเชย pdf ของ Toon BSDF (size .88)


def nodes(mat):
    mat.use_nodes = True
    nt = mat.node_tree
    nt.nodes.clear()
    if isinstance(mat, bpy.types.Material): mat.cycles.emission_sampling = 'NONE'    # ไม่ให้ emission แย่ง sample แสงกับดวงอาทิตย์ (ต้นเหตุ grain)
    return nt


class G:
    """ตัวช่วยต่อ node แบบสั้น"""
    def __init__(s, nt): s.nt = nt
    def n(s, t, **kw):
        x = s.nt.nodes.new(t)
        for k, v in kw.items(): setattr(x, k, v)
        return x
    def set(s, sock, v):
        if isinstance(v, bpy.types.NodeSocket): s.nt.links.new(v, sock)
        elif v is not None:
            if sock.type == 'RGBA' and len(v) == 3: v = (*v, 1)
            sock.default_value = v
    def math(s, op, a, b=None, c=None, clamp=False):
        x = s.n('ShaderNodeMath', operation=op, use_clamp=clamp)
        for i, v in enumerate((a, b, c)):
            if v is not None: s.set(x.inputs[i], v)
        return x.outputs[0]
    def vmath(s, op, a, b=None, out=0):
        x = s.n('ShaderNodeVectorMath', operation=op)
        s.set(x.inputs[0], a)
        if b is not None: s.set(x.inputs[3 if op == 'SCALE' else 1], b)
        return x.outputs[out]
    def mix(s, f, a, b, mode='MIX'):
        x = s.n('ShaderNodeMix', data_type='RGBA', blend_type=mode)
        s.set(x.inputs[0], f); s.set(x.inputs[6], a); s.set(x.inputs[7], b)
        return x.outputs[2]
    def emit(s, col, e=1.0):
        x = s.n('ShaderNodeEmission'); s.set(x.inputs[0], col); s.set(x.inputs[1], e)
        return x.outputs[0]
    def add(s, a, b):
        x = s.n('ShaderNodeAddShader'); s.set(x.inputs[0], a); s.set(x.inputs[1], b)
        return x.outputs[0]
    def mixs(s, f, a, b):
        x = s.n('ShaderNodeMixShader'); s.set(x.inputs[0], f); s.set(x.inputs[1], a); s.set(x.inputs[2], b)
        return x.outputs[0]
    def transp(s): return s.n('ShaderNodeBsdfTransparent').outputs[0]
    def attr(s, name, out='Fac'):
        return s.n('ShaderNodeAttribute', attribute_name=name).outputs[out]
    def step(s, v, edge, soft=0.02):
        x = s.n('ShaderNodeMapRange', interpolation_type='SMOOTHSTEP')
        s.set(x.inputs[0], v); x.inputs[1].default_value = edge - soft; x.inputs[2].default_value = edge + soft
        return x.outputs[0]
    def frame(s):
        """เลขเฟรมปัจจุบัน (driver แบบ simple expression ใช้ได้โดยไม่ต้องเปิด auto-run)"""
        x = s.n('ShaderNodeValue')
        x.outputs[0].driver_add('default_value').driver.expression = 'frame'
        return x.outputs[0]
    def out(s, sh):
        o = s.n('ShaderNodeOutputMaterial'); s.nt.links.new(sh, o.inputs[0])


def power_lights():
    """ไฟพลังสองดวง (น้ำแข็ง/ทอง) คำนวณใน shader แทนหลอดไฟจริง จึงไม่มี noise; build.py ใส่คีย์ให้ pos/energy"""
    ng = bpy.data.node_groups.get('PowerLights')
    if ng: return ng
    ng = bpy.data.node_groups.new('PowerLights', 'ShaderNodeTree'); ng.interface.new_socket('Color', in_out='OUTPUT', socket_type='NodeSocketColor'); g = G(ng)
    geo = g.n('ShaderNodeNewGeometry'); tot = None
    for nm, col in (('ice', (.22, .62, 1.0)), ('gold', (1.0, .52, .10))):
        p = g.n('ShaderNodeCombineXYZ', name=nm + '_pos'); e = g.n('ShaderNodeValue', name=nm + '_e'); e.outputs[0].default_value = 0
        d = g.vmath('SUBTRACT', p.outputs[0], geo.outputs['Position']); r = g.vmath('LENGTH', d, out=1)
        lam = g.step(g.vmath('DOT_PRODUCT', g.vmath('NORMALIZE', d), geo.outputs['Normal'], 1), .12, .03)
        fall = g.math('DIVIDE', e.outputs[0], g.math('ADD', g.math('MULTIPLY', r, r), .25)); fall = g.math('MINIMUM', g.math('MULTIPLY', fall, g.math('MULTIPLY_ADD', lam, .85, .15)), .85)
        x = g.mix(fall, (0, 0, 0), col); tot = x if tot is None else g.mix(1, tot, x, 'ADD')
    o = g.n('NodeGroupOutput'); ng.links.new(tot, o.inputs[0]); return ng


def cel(g, color, shadow=SHADOW, rim=0.0, rim_col=(1.0, .62, .30), size=.88, glow=None, normal=None, spec=None):
    """สองโทนขอบคม: เงา = emission, ส่วนโดนแสง = Toon BSDF (ได้เงาตกกระทบจริงแบบไม่มี noise)"""
    sh = g.mix(1.0, color, shadow, 'MULTIPLY')
    lit = g.mix(1.0, color, tuple(1 - x * .92 for x in shadow), 'MULTIPLY')
    t = g.n('ShaderNodeBsdfToon', component='DIFFUSE')
    g.set(t.inputs[0], lit); t.inputs[1].default_value = size; t.inputs[2].default_value = .04
    if normal is not None: g.set(t.inputs['Normal'], normal)
    r = g.add(g.emit(sh), t.outputs[0])
    if rim:
        lw = g.n('ShaderNodeLayerWeight'); lw.inputs[0].default_value = .5
        geo = g.n('ShaderNodeNewGeometry')
        back = g.vmath('DOT_PRODUCT', geo.outputs['Normal'], tuple(-SUN_DIR), 1)
        k = g.math('MULTIPLY', g.step(lw.outputs['Facing'], .74, .03), g.step(back, .12, .06))
        r = g.add(r, g.emit(rim_col, g.math('MULTIPLY', k, rim)))
    pl = g.n('ShaderNodeGroup'); pl.node_tree = power_lights(); r = g.add(r, g.emit(g.mix(1, g.mix(.18, color, (1, 1, 1)), pl.outputs[0], 'MULTIPLY')))
    if glow is not None: r = g.add(r, g.emit(*glow))
    return r


def outline_mat(col=(.035, .02, .05)):
    m = bpy.data.materials.get('outline')
    if m: return m
    m = bpy.data.materials.new('outline'); g = G(nodes(m))
    b = g.n('ShaderNodeNewGeometry').outputs['Backfacing']
    cam = g.n('ShaderNodeLightPath').outputs['Is Camera Ray']
    f = g.math('MULTIPLY', g.math('SUBTRACT', 1.0, b), cam)
    g.out(g.mixs(f, g.transp(), g.emit(col)))
    return m


def add_outline(o, th=.0022, vg=None):
    n = len(o.data.materials)
    o.data.materials.append(outline_mat())
    md = o.modifiers.new('Outline', 'SOLIDIFY')
    md.thickness = -th; md.offset = -1; md.use_flip_normals = True; md.use_rim = False
    md.material_offset = n
    if n > 1: md.material_offset = n       # ทุกวัสดุชี้ไป outline (ค่าเกินถูก clamp)
    md.use_quality_normals = False
    if vg: md.vertex_group = vg; md.thickness_vertex_group = 0
    return md


def mesh_obj(name, v, f, mat=None, smooth=True, col=None):
    me = bpy.data.meshes.new(name)
    me.from_pydata([tuple(map(float, x)) for x in v], [], [tuple(map(int, x)) for x in f]); me.update()
    o = bpy.data.objects.new(name, me)
    (col or bpy.context.scene.collection).objects.link(o)
    if mat: me.materials.append(mat)
    me.shade_smooth() if smooth else me.shade_flat()
    return o


def fattr(o, name, vals, dom='POINT'):
    a = o.data.attributes.new(name, 'FLOAT', dom); a.data.foreach_set('value', np.asarray(vals, np.float32)); return a


def coll(name):
    c = bpy.data.collections.get(name)
    if not c:
        c = bpy.data.collections.new(name); bpy.context.scene.collection.children.link(c)
    return c


def fcurve(idb, path, idx, frames, vals, interp='LINEAR', group=None):
    """เขียน fcurve ตรง ๆ แบบเร็ว รองรับ layered action ของ Blender 5"""
    ad = idb.animation_data or idb.animation_data_create()
    if not ad.action:
        a = bpy.data.actions.new(idb.name + '_act'); ad.action = a
        slot = a.slots.new(idb.id_type, idb.name); ad.action_slot = slot
        a.layers.new('L').strips.new(type='KEYFRAME')
    a = ad.action
    bag = a.layers[0].strips[0].channelbag(ad.action_slot, ensure=True)
    fc = bag.fcurves.new(path, index=idx)
    n = len(frames); fc.keyframe_points.add(n)
    co = np.empty(n * 2, np.float32); co[0::2] = frames; co[1::2] = vals
    fc.keyframe_points.foreach_set('co', co)
    en = {'CONSTANT': 0, 'LINEAR': 1, 'BEZIER': 2}[interp]
    fc.keyframe_points.foreach_set('interpolation', np.full(n, en, np.int32))
    fc.update(); return fc
