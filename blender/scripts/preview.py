import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
def setup(w=1280, h=720, spp=12):
    sc = bpy.context.scene; sc.render.engine = 'CYCLES'; cy = sc.cycles
    cy.samples = spp; cy.use_adaptive_sampling = False; cy.use_denoising = False; cy.max_bounces = 0; cy.diffuse_bounces = 0
    cy.transparent_max_bounces = 24; cy.pixel_filter_type = 'BLACKMAN_HARRIS'; cy.filter_width = 1.4; cy.sampling_pattern = 'BLUE_NOISE' if False else cy.sampling_pattern
    sc.view_settings.view_transform = 'Standard'; sc.render.resolution_x = w; sc.render.resolution_y = h; sc.render.fps = FPS
    sc.render.use_persistent_data = True
    return sc
def sun():
    l = bpy.data.lights.new('Sun', 'SUN'); l.angle = 0; l.energy = SUN_E; l.color = SUN_COL
    o = bpy.data.objects.new('Sun', l); bpy.context.scene.collection.objects.link(o); o.rotation_euler = SUN_DIR.to_track_quat('-Z', 'Y').to_euler(); return o
def cam_to(cam, loc, tgt, lens=50, roll=0):
    cam.location = loc; q = (Vector(tgt) - Vector(loc)).to_track_quat('-Z', 'Y'); cam.rotation_euler = (q.to_matrix() @ Matrix.Rotation(roll, 3, 'Z')).to_euler(); cam.data.lens = lens
if __name__ == '__main__':
    bpy.ops.wm.open_mainfile(filepath=f'{WORK}/chars.blend'); sc = setup(1000, 640, 8); sun()
    w = bpy.data.worlds.new('w'); sc.world = w; w.color = (0, 0, 0)
    cam = bpy.data.objects.new('cam', bpy.data.cameras.new('cam')); sc.collection.objects.link(cam); sc.camera = cam
    m = bpy.data.materials.new('bg'); g = G(nodes(m)); g.out(g.emit((.45, .42, .5)))
    mesh_obj('bg', [(-9, 5, -5), (9, 5, -5), (9, 5, 9), (-9, 5, 9)], [(0, 1, 2, 3)], m).visible_shadow = False
    bpy.data.objects['min'].location.x = .85
    for c in ('pakpong', 'min'):
        P = bpy.data.objects[c].pose.bones
        for s, k in (('L', 1), ('R', -1)): P[f'J_Bip_{s}_UpperArm'].rotation_mode = 'XYZ'; 
        import itertools
        for s, k in (('L', 1), ('R', -1)):
            b = P[f'J_Bip_{s}_UpperArm']; b.rotation_mode = 'QUATERNION'
            r = b.bone.matrix_local.to_3x3(); b.rotation_quaternion = (r.inverted() @ Matrix.Rotation(math.radians(58 * k), 3, 'Y') @ r).to_quaternion()
    import time
    for i, (l, t, f) in enumerate([((.42, -4.6, 1.2), (.42, 0, .87), 62), ((.42, -2.6, 1.6), (.42, 0, 1.52), 75), ((3.2, -3, 1.9), (.42, 0, 1.45), 90), ((-1.5, 3.5, 1.8), (.42, 0, 1.2), 60), ((0, -1.5, 1.6), (0, 0, 1.6), 75), ((.85, -1.5, 1.6), (.85, 0, 1.58), 75)]):
        cam_to(cam, l, t, f); sc.render.filepath = f'{WORK}/pv{i}.png'; t0 = time.time(); bpy.ops.render.render(write_still=True); print('t', time.time() - t0)
