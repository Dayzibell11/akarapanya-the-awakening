"""เรนเดอร์เฟรม: python3 render.py <เริ่ม> <จบ> [step] [scale%] [spp] [โฟลเดอร์] [threads]"""
import sys, os; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *
import time
a = sys.argv[1:] + [None] * 7; f0, f1 = int(a[0]), int(a[1]); step = int(a[2] or 1); sc_ = int(a[3] or 100); spp = int(a[4] or 8); out = a[5] or f'{WORK}/frames'; th = int(a[6] or 0)
bpy.ops.wm.open_mainfile(filepath=f'{WORK}/duel.blend'); sc = bpy.context.scene; sc.render.resolution_percentage = sc_; sc.cycles.samples = spp
if th: sc.render.threads_mode = 'FIXED'; sc.render.threads = th
os.makedirs(out, exist_ok=True); sc.render.image_settings.file_format = 'PNG'; sc.render.image_settings.compression = 20
for f in range(f0, f1 + 1, step):
    p = f'{out}/f{f:04d}.png'
    if os.path.exists(p): continue
    t = time.time(); sc.frame_set(f); sc.render.filepath = p + '.tmp.png'; bpy.ops.render.render(write_still=True); os.replace(p + '.tmp.png', p); print('FRAME', f, round(time.time() - t, 2), flush=True)
