"""ตกแต่งภาพ + มิกซ์เสียง + เข้ารหัส: เส้นความเร็ว impact frame แสงฟุ้ง ซับไทย ขอบดำ โลโก้
python3 post.py <out.mp4> [f0 f1] [stills_dir]"""
import sys, os, subprocess, wave, glob; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, cv2, choreo as C
from concurrent.futures import ProcessPoolExecutor
from PIL import Image, ImageDraw, ImageFont, features
from fontTools.ttLib import TTFont
W = C.WORK; REPO = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../..')); T, NF = C.T, C.NF
OW, OH = 1920, 1080; END_F = int(3.4 * 24)                                    # การ์ดท้าย
cv2.setNumThreads(1)
FONT = W + 'kanit600.ttf'; FONT4 = W + 'kanit400.ttf'
for a, b in ((FONT, 'kanit-600.woff2'), (FONT4, 'kanit-400.woff2')):
    if not os.path.exists(a): f = TTFont(f'{REPO}/{b}'); f.flavor = None; f.save(a)
f_of = lambda s: int(np.searchsorted(T, s - 1e-6))
GLD, ICE = np.array([1, .72, .25]), np.array([.55, .85, 1])
# (story เริ่ม, จบ, สี, แบบ, จุดศูนย์กลาง uv)
LINES = [(7.75, 8.44, GLD, 'side', None), (8.95, 9.0, None, 'radial', (.5, .45)), (12.89, 13.10, ICE, 'radial', (.55, .45)), (14.45, 15.10, ICE, 'radial', (.45, .5)), (15.95, 16.52, GLD, 'radial', (.55, .4)), (16.53, 17.0, None, 'side', None),
         (18.0, 18.9, ICE, 'radial', (.5, .42)), (19.0, 20.25, GLD, 'radial', (.48, .42)), (20.62, 21.24, None, 'side', None), (21.40, 22.95, None, 'radial', (.5, .48))]
IMPACT = [(10.07, 1), (11.30, 1), (12.89, 3), (16.52, 3), (21.36, 4)]         # จำนวนเฟรม impact
FLASH = [(16.52, 3, 3), (21.36, 4, 3)]
def ease(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def speedlines(fi, col, kind, ctr):
    r = np.random.default_rng(fi // 2 + 7); L = np.zeros((OH, OW), np.uint8)
    if kind == 'radial':
        cx, cy = ctr[0] * OW, ctr[1] * OH
        for _ in range(105):
            a = r.uniform(0, 2 * np.pi); d0 = r.uniform(.50, .95) * OH; w = r.uniform(.0015, .009); R = 2300; ca, sa = np.cos(a), np.sin(a)
            p = [(cx + ca * d0 * 1.25, cy + sa * d0), (cx + np.cos(a - w) * R, cy + np.sin(a - w) * R), (cx + np.cos(a + w) * R, cy + np.sin(a + w) * R)]; cv2.fillPoly(L, [np.array(p, np.int32)], int(r.uniform(90, 230)), cv2.LINE_AA)
    else:
        for _ in range(46):
            y = r.uniform(0, OH); k = abs(y / OH - .5) * 2
            if r.random() > k ** .8 + .1: continue
            x = r.uniform(-300, OW); l = r.uniform(300, 1300); h = r.uniform(1, 5); cv2.fillPoly(L, [np.array([(x, y), (x + l / 2, y - h), (x + l, y), (x + l / 2, y + h)], np.int32)], int(r.uniform(80, 200)), cv2.LINE_AA)
    return (L / 255.)[..., None] * (col if col is not None else np.array([1, .97, .92]))
def text(img, s, y, size, col=(255, 255, 255), font=FONT, alpha=1., stroke=5, sc=(18, 10, 30)):
    im = Image.new('RGBA', (OW, OH)); d = ImageDraw.Draw(im); f = ImageFont.truetype(font, size, layout_engine=ImageFont.Layout.RAQM if features.check('raqm') else None); w = d.textlength(s, font=f)
    d.text(((OW - w) / 2, y), s, font=f, fill=(*col, 255), stroke_width=stroke, stroke_fill=(*sc, 235)); a = np.asarray(im, np.float32) / 255; k = a[..., 3:] * alpha; return img * (1 - k) + a[..., :3] * k
def grade(x):
    x = np.clip(x, 0, 1.6); return np.clip(x, 0, 1) * .82 + (np.clip(x, 0, 1) ** 2 * (3 - 2 * np.clip(x, 0, 1))) * .18
yy, xx = np.mgrid[0:OH, 0:OW].astype(np.float32); VIG = (1 - .30 * np.clip(((xx / OW - .5) ** 2 * 1.5 + (yy / OH - .5) ** 2 * 1.7) * 1.7, 0, 1) ** 1.3)[..., None]
def frame(i):
    src = cv2.imread(f'{W}frames/f{i + 1:04d}.png'); src = cv2.bilateralFilter(src, 5, 16, 2.2)     # เก็บ grain โดยรักษาเส้นขอบ
    im = cv2.resize(src, (OW, OH), interpolation=cv2.INTER_LANCZOS4)[..., ::-1].astype(np.float32) / 255; t = T[i]
    # แสงฟุ้ง
    s = cv2.resize(im, (OW // 4, OH // 4), interpolation=cv2.INTER_AREA); lum = s.max(-1, keepdims=True); sat = lum - s.min(-1, keepdims=True); b = s * np.clip((lum - .90) / .10, 0, 1) * (.25 + .75 * np.clip(sat * 3, 0, 1)); g = sum(cv2.GaussianBlur(b, (0, 0), k) * w for k, w in ((4, .22), (14, .26), (40, .22))); im = im + cv2.resize(g, (OW, OH)) * .9
    for a, z, col, kind, c in LINES:
        if a <= t < z: im = im + speedlines(i, col, kind, c) * .8 * min(1, (t - a) / .1 + .3)
    im = grade(im * VIG)
    for s0, n in IMPACT:
        k = i - f_of(s0)
        if 0 <= k < n and n > 1:                                               # ขาวดำคอนทราสต์จัดแบบ sakuga
            Y = (im @ np.array([.3, .5, .2])); m = np.clip((cv2.GaussianBlur(Y.astype(np.float32), (0, 0), 1.2) - .50) / .06, 0, 1)[..., None]; m = 1 - m if k % 2 == 0 else m
            u8 = np.clip(cv2.GaussianBlur(im.astype(np.float32), (0, 0), 1.4) * 255, 0, 255).astype(np.uint8); ed = np.max([cv2.Canny(u8[..., c], 45, 110) for c in range(3)], 0); ed = cv2.GaussianBlur(cv2.dilate(ed, np.ones((3, 3), np.uint8)), (0, 0), .8)[..., None] / 255.; m = m * (1 - ed) + (1 - m) * ed   # ลายเส้นตัวละครกลับสี ให้ยังอ่านท่าออก
            tint = np.array([.10, .02, .16]) if k % 2 == 0 else np.array([.02, .03, .10]); im = m * np.array([1., .98, .94]) + (1 - m) * tint; r = speedlines(i, None, 'radial', (.5, .46)); im = np.abs(im - r * .9) if k % 2 else np.clip(im + r * .5, 0, 1)
        elif k == 0: im = np.clip(im * 1.15 + .10, 0, 1)
        dt = k / 24
        if 0 <= k < 7 and n >= 1:                                              # สีเหลื่อมหลังกระแทก
            o = int(round((3 + n * 2.2) * (1 - k / 7)))
            if o: im = np.stack([np.roll(im[..., 0], o, 1), im[..., 1], np.roll(im[..., 2], -o, 1)], -1)
    wh = ease((t - 22.35) / .55) if t < 23.0 else 1 - ease((t - 23.03) / .75); im = im + (1 - im) * np.clip(wh, 0, 1) * np.array([1, .99, .97])
    fo = i / 24; im = im * ease(fo / .5) * (1 - ease((i - (NF - 14)) / 13))
    im[:int(OH * .058)] = 0; im[-int(OH * .058):] = 0
    if fo < 2.6:
        a = float(ease((fo - .45) / .35) * (1 - ease((fo - 2.1) / .4))); im = text(im, 'ดาดฟ้าสถาบันอัครปัญญาวิทยา — หลังเลิกเรียน', 880, 46, font=FONT4, alpha=a)
    for s0, who, key, th in C.LINES:
        x = fo - C.out_time(s0); d = max(1.05, C.VOICE[key]['dur'] + .15)
        if 0 <= x < d: im = text(im, th, 892, 58, col=(205, 238, 255) if who == 'pakpong' else (255, 236, 190), alpha=float(min(1, x / .08, (d - x) / .12)))
    return np.clip(im * 255 + .5, 0, 255).astype(np.uint8)
def endcard(k):
    t = k / 24; bg = np.array([.035, .025, .06]) * np.ones((OH, OW, 3)); lg = np.asarray(Image.open(f'{REPO}/logo.webp').convert('RGBA'), np.float32) / 255; s = 1.0 + .04 * t; w = int(900 * s); h = int(w * lg.shape[0] / lg.shape[1]); lg = cv2.resize(lg, (w, h), interpolation=cv2.INTER_AREA); x, y = (OW - w) // 2, 430 - h // 2; a = float(ease(t / .45)); y0 = max(0, y); lg = lg[y0 - y:]
    g = np.exp(-(((xx - OW * .36) / 520) ** 2 + ((yy - 430) / 260) ** 2))[..., None] * np.array([.08, .30, .55]) + np.exp(-(((xx - OW * .64) / 520) ** 2 + ((yy - 430) / 260) ** 2))[..., None] * np.array([.55, .30, .05]); im = bg + g * a
    K = lg[..., 3:] * a; im[y0:y0 + lg.shape[0], x:x + w] = im[y0:y0 + lg.shape[0], x:x + w] * (1 - K) + lg[..., :3] * K; b = float(ease((t - .5) / .4))
    im = text(im, 'ปกป้อง  VS  มิน', 720, 60, alpha=b)
    o = Image.new('RGBA', (OW, OH)); d = ImageDraw.Draw(o); A, J = ImageFont.truetype(FONT4, 26), ImageFont.truetype(W + 'jp.ttf', 26)
    runs = [('VOICEVOX:', A), ('離途', J), ('          VOICEVOX:', A), ('玄野武宏', J)]; x_ = (OW - sum(d.textlength(q, font=f) for q, f in runs)) / 2
    for q, f in runs: d.text((x_, 872), q, font=f, fill=(255, 255, 255, 255), anchor='ls'); x_ += d.textlength(q, font=f)
    k_ = np.asarray(o, np.float32)[..., 3:] / 255 * b * .8; im = im * (1 - k_) + k_
    for j, (tx, fn) in enumerate((('เพลง: Fragile Symphony — yoru454 (Suno)   Battle Theme A — cynicmusic (CC0)   เสียงประกอบ: Kenney / OpenGameArt (CC0)', FONT4),
                                 ('โมเดลฐาน: VRoid Studio sample (CC0)   ท่าต่อสู้: CMU Motion Capture (mocap.cs.cmu.edu), Quaternius (CC0)', FONT4))): im = text(im, tx, 890 + 44 * j, 26, font=fn, alpha=b * .8, stroke=0)
    return np.clip(im * (1 - ease((t - 2.9) / .45)) * 255, 0, 255).astype(np.uint8)
def any_frame(i): return (frame(i) if i < NF else endcard(i - NF)).tobytes()

# ---------- เสียง ----------
SR = 44100
def load(n):
    w = wave.open(f'{W}src/sfx/{n}.wav'); a = np.frombuffer(w.readframes(w.getnframes()), np.int16).reshape(-1, w.getnchannels()).astype(np.float32) / 32768; assert w.getframerate() == SR, w.getframerate(); return a if a.shape[1] == 2 else np.repeat(a, 2, 1)
def audio(path):
    N = int((NF + END_F) / 24 * SR); mix = np.zeros((N + SR * 9, 2), np.float32); vo = np.zeros_like(mix)
    def put(n, s, g=1., out=None, pan=0., dst=mix, cut=None, rate=1.):
        a = load(n); a = a[:int(cut * SR)] if cut else a
        if rate != 1: ix = np.arange(0, len(a) - 1, rate); a = np.stack([np.interp(ix, np.arange(len(a)), a[:, k]) for k in (0, 1)], 1).astype(np.float32)
        if cut: a = a.copy(); a[-2000:] *= np.linspace(1, 0, 2000)[:, None]
        p = int((C.out_time(s) if out is None else out) * SR); a = a[:len(mix) - p]; dst[p:p + len(a)] += a * g * np.array([1 - max(0, pan), 1 + min(0, pan)])
    for k in range(3): put('amb_rooftop', 0, .55, out=k * 12.5)
    # เพลง: เข้าจังหวะตอนเริ่มวิ่ง
    m = load('battle'); p = int(C.out_time(6.9) * SR); e = int(C.out_time(22.45) * SR); L = e - p; seg = m[:L].copy(); env = np.ones(L); env[:8000] = np.linspace(0, 1, 8000); env[-int(.5 * SR):] = np.linspace(1, 0, int(.5 * SR)); mix[p:e] += seg * (env * .36)[:, None]
    m = load('fragile_symphony'); p2 = int((C.out_time(23.2)) * SR); L = N - p2; seg = m[:L].copy(); env = np.ones(L); env[:SR] = np.linspace(0, 1, SR); env[-int(1.2 * SR):] = np.linspace(1, 0, int(1.2 * SR)); mix[p2:N] += seg * (env * .42)[:, None]
    m = load('fragile_symphony'); p3 = int(C.out_time(6.7) * SR); seg = m[:p3].copy(); env = np.ones(p3); env[:SR] = np.linspace(0, 1, SR); env[-SR // 2:] = np.linspace(1, 0, SR // 2); mix[:p3] += seg * (env * .26)[:, None]
    for s, who, k, _ in C.LINES:
        put(k, s, 1.15, dst=vo) if os.path.exists(f'{W}src/sfx/{k}.wav') else print('ไม่มีเสียง', k)
    E = [('charge_1', 3.0, .35), ('charge_2', 6.9, .6), ('burst', 7.72, .55, 1.6), ('dash_1', 7.74, .8), *[(f'step_run_{1 + i % 4}', 7.8 + i * .13, .5) for i in range(5)],
         ('whoosh_1', 8.58, .8), ('parry_1', 8.76, .7), ('whoosh_2', 9.05, .8), ('swing_1', 9.2, .7), ('whoosh_3', 9.6, .9), ('whoosh_1', 9.92, .7), ('punch_1', 10.07, .9), ('hit_frost_1', 10.07, .9), ('swing_2', 10.48, .8), ('block_1', 10.62, .8), ('hit_frost_2', 10.62, .6),
         ('whoosh_heavy_2', 11.08, .9), ('kick_1', 11.30, .9), ('hit_kinetic_1', 11.30, .9), ('whoosh_heavy_1', 11.95, .5, 1.0), ('evade', 12.05, .4), ('whoosh_1', 12.66, .9), ('kick_2', 12.89, 1.), ('hit_heavy_1', 12.89, 1.), ('hit_frost_3', 12.89, .9), ('smash_1', 12.90, .8), ('whoosh_2', 13.15, .8),
         ('land_1', 13.80, .9), ('step_run_1', 13.9, .5), ('freeze', 14.25, .9), ('ice_spikes_1', 14.36, .9), ('ice_spikes_2', 14.70, .8), ('dash_2', 15.05, .8), ('whoosh_heavy_2', 15.12, .8), ('charge_2', 15.55, .6), ('ice_grave', 15.88, .75, 1.2), ('whoosh_heavy_1', 16.12, .8, 1.0),
         ('smash_2', 16.52, 1.), ('hit_heavy_2', 16.52, 1.), ('shatter', 16.52, 1.), ('hit_kinetic_4', 16.52, .9), ('shatter', 16.60, .6), ('land_2', 17.2, .6), ('ult_ready', 17.6, .8), ('freeze', 18.55, .5), ('charge_1', 18.9, .8), ('charge_2', 19.5, .8), ('wave', 20.0, .55),
         ('dash_1', 20.55, .9), ('dash_2', 20.62, .8), *[(f'step_run_{1 + i % 4}', 20.7 + i * .11, .45) for i in range(6)], ('smash_3', 21.36, 1.), ('hit_heavy_1', 21.36, 1.), ('release', 21.38, .9), ('ult', 21.40, .75), ('burst', 22.30, 1.1), ('ice_grave', 22.5, .8), ('shatter', 22.75, .5)]
    for x in E: put(x[0], x[1], x[2] * .72, cut=x[3] if len(x) > 3 else None)
    # เบสกระแทก
    for s, g in ((10.07, .35), (11.30, .4), (12.89, .8), (16.52, .9), (21.36, 1.), (22.35, 1.)):
        n = int(.7 * SR); q = np.arange(n) / SR; w = np.sin(2 * np.pi * (38 * q + 60 * (1 - np.exp(-q * 14)) / 14)) * np.exp(-q * 6) * g * .55; p = int(C.out_time(s) * SR); mix[p:p + n] += w[:, None]
    put('land_1', 25.75, .3)
    env = np.abs(vo).max(1); k = int(.12 * SR); env = np.convolve(env, np.ones(k) / k, 'same'); mix *= (1 - .55 * np.clip(env * 9, 0, 1))[:, None]; mix = (mix + vo)[:N]; mix = np.tanh(mix * 1.05) * .94
    w = wave.open(path, 'wb'); w.setnchannels(2); w.setsampwidth(2); w.setframerate(SR); w.writeframes((mix * 32767).astype(np.int16).tobytes()); w.close(); print('audio', N / SR, 'peak', np.abs(mix).max())

if __name__ == '__main__':
    out = sys.argv[1]
    if out == 'still': [cv2.imwrite(f'{W}still_{i}.png', np.frombuffer(any_frame(int(i)), np.uint8).reshape(OH, OW, 3)[..., ::-1]) for i in sys.argv[2:]]; sys.exit()
    audio(W + 'mix.wav')
    if out == 'audio': sys.exit()
    p = subprocess.Popen(['ffmpeg', '-y', '-v', 'error', '-f', 'rawvideo', '-pix_fmt', 'rgb24', '-s', f'{OW}x{OH}', '-r', '24', '-i', '-', '-i', W + 'mix.wav', '-c:v', 'libx264', '-preset', 'medium', '-crf', '22', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', '-movflags', '+faststart', '-shortest', out], stdin=subprocess.PIPE)
    with ProcessPoolExecutor(4) as ex:
        for b in ex.map(any_frame, range(NF + END_F), chunksize=4): p.stdin.write(b)
    p.stdin.close(); p.wait(); print('done', out)
