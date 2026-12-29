"""คิวบู๊ทั้งเรื่อง (ไม่พึ่ง bpy): เวลาเรื่อง (story วินาที) -> ท่า ตำแหน่ง สีหน้า กล้อง
เวลาจริงของวิดีโอได้จาก WARP (hit-stop / สโลว์โมชัน)"""
import numpy as np, pickle, os, math, json
from fk import q2m, fk, S as WORK
FPS = 24
END = 28.4
# ---------- เวลา ----------
HOLD = [(9.76, .10), (10.07, .16), (10.62, .10), (11.30, .14), (12.89, .30), (16.52, .20), (21.36, .25)]     # (story, ค้างกี่วินาทีจริง)
SLOW = [(12.80, 12.89, .5), (12.89, 13.12, .35), (15.55, 15.85, .45), (16.40, 16.52, .45), (16.52, 16.75, .35), (21.28, 21.36, .4), (21.36, 21.75, .5)]
def warp():
    """คืน story time ของแต่ละเฟรมวิดีโอ"""
    s, out, sub = 0., [], 40; dt = 1 / FPS / sub; holds = sorted(HOLD); hi = 0; left = 0
    while s < END:
        out.append(s)
        for _ in range(sub):
            if left > 0: left -= dt; continue
            r = next((q for a, b, q in SLOW if a <= s < b), 1.)
            s += dt * r
            if hi < len(holds) and s >= holds[hi][0]: left = holds[hi][1]; hi += 1
    return np.array(out)
T = warp(); NF = len(T)
def out_time(s): return float(np.interp(s, T, np.arange(NF) / FPS))

# ---------- ท่า: (เริ่ม, คลิป, วินาทีเริ่มในคลิป, ความเร็ว, เบลนด์, ค้างที่วินาทีในคลิป) ----------
SEG = {
 'pakpong': [
  (0, 'L_Idle_Loop', 0, 1, 0, None), (2.2, 'Cast_Idle', 0, .8, .6, None), (5.4, 'St_pakpong', .2, .9, .4, None),
  (8.50, 'Parry', 0, 1.15, .10, None), (9.00, 'Slip_R', 0, 1.1, .10, None), (9.42, 'Duck', 0, 1.1, .10, None),
  (9.82, 'Pk_Palm', 0, .88, .08, None), (10.42, 'Pk_Blade', 0, .85, .10, None), (10.95, 'Guard_Loop', 0, 1, .14, None), (11.29, 'Guard_Hit', 0, .8, .05, None),
  (11.62, 'Guard_Loop', .4, 1, .12, None), (11.98, 'Hop_B', 0, 1, .08, None), (12.44, 'SideKick', 0, .955, .10, None), (13.55, 'Fight_Idle', 0, 1, .22, None),
  (14.00, 'Cast_Ground', 0, 1.0, .15, None), (15.0, 'Fight_Idle', .5, 1, .2, None), (15.85, 'Shield_Loop', 0, 1, .20, None), (16.53, 'Skid', 0, .9, .10, None),
  (17.55, 'Cast_Idle', 0, 1, .3, None), (18.7, 'Cast_Spread', 0, .55, .3, .50), (20.25, 'Rush_pakpong', 0, .9, .15, .34), (20.62, 'L_Sprint_Loop', 0, 1.15, .12, None),
  (21.11, 'Pk_Palm', 0, .88, .10, .22), (23.01, 'L_Idle_Loop', 0, 1, 0, None), (24.6, 'Grab', 0, .42, .4, .28)],
 'min': [
  (0, 'L_Idle_Loop', 1.5, 1, 0, None), (.7, 'Ac_Crack', 0, .9, .3, None), (3.0, 'L_Ready_Loop', 0, 1, .3, None), (5.0, 'Ac_Beckon', 0, .85, .3, None), (6.75, 'St_min', 0, 1, .3, None),
  (7.35, 'Charge', 0, 1.0, .15, None), (7.75, 'L_Sprint_Loop', 0, 1.2, .14, None), (8.48, 'Jab', 0, .97, .10, None), (8.96, 'Cross', 0, 1.0, .08, None), (9.44, 'Hook', 0, .95, .10, None),
  (10.08, 'Hit_G', 0, .9, .04, None), (10.52, 'Guard_Hit', 0, .7, .08, None), (10.85, 'Round_R', 0, 1.0, .10, None), (11.75, 'WheelKick', 0, 1.0, .14, None),
  (12.62, 'Fight_Idle', 0, 1, .14, None), (12.90, 'Blown', .06, .62, .05, .36), (13.45, 'BackFlip', .25, 1.4, .16, None), (13.80, 'Skid', 0, .95, .14, None), (14.70, 'L_Sprint_Loop', 0, 1.2, .14, None),
  (15.08, 'SideFlip', .1, 1.15, .10, None), (15.88, 'Mi_Super', 0, .63, .14, .42), (16.78, 'LandLow', 0, 1, .16, None), (17.35, 'Hop_B', 0, .9, .1, None), (17.75, 'Fight_Idle', 0, 1, .15, None),
  (18.7, 'Mi_Brace', 0, .55, .3, .55), (20.25, 'Rush_min', 0, .9, .15, .34), (20.62, 'L_Sprint_Loop', .2, 1.15, .12, None), (21.05, 'Mi_Straight', 0, .97, .10, .30),
  (23.01, 'Lie_Loop', 0, 1, 0, None), (25.7, 'GetUp', 0, .62, .3, .55)],
}
# ---------- เส้นทาง: (t, x, y, z) ผ่าน smoothstep  ----------
PATH = {
 'pakpong': [(0, -2.6, 0, 0), (9.80, -2.6, 0, 0), (10.0, -2.42, 0, 0), (10.42, -2.42, 0, 0), (10.60, -2.02, 0, 0), (11.29, -2.02, 0, 0), (11.62, -2.45, 0, 0), (11.98, -2.45, 0, 0), (12.28, -2.95, 0, 0),
             (12.46, -2.95, 0, 0), (12.86, -2.02, 0, 0), (13.5, -2.02, 0, 0), (16.52, -2.02, 0, 0), (17.35, -5.2, 0, 0), (20.3, -5.2, 0, 0), (21.33, -2.08, 0, 0), (23.0, -2.08, 0, 0), (23.01, -1.75, 0, 0), (30, -1.75, 0, 0)],
 'min': [(0, 3.4, 0, 0), (7.6, 3.4, 0, 0), (8.62, -1.60, 0, 0), (9.0, -1.60, 0, 0), (9.2, -1.64, 0, 0), (9.7, -1.66, 0, 0), (10.07, -1.38, 0, 0), (10.42, -1.02, 0, 0), (10.9, -.95, 0, 0), (11.26, -1.03, 0, 0), (11.75, -1.20, 0, 0),
         (12.18, -1.80, 0, 0), (12.5, -1.30, 0, 0), (12.89, -.93, 0, 0), (13.35, 1.5, 0, .75), (13.80, 3.1, 0, 0), (14.62, 4.4, 0, 0), (14.78, 4.4, 0, 0), (15.10, 3.7, 0, .05), (15.68, 1.7, 0, 2.05), (16.0, .75, 0, 1.75), (16.52, -.42, 0, .10),
         (16.80, -.75, 0, 0), (17.35, -.75, 0, 0), (17.72, 1.5, 0, 0), (20.3, 1.5, 0, 0), (21.33, -.10, 0, 0), (23.0, -.10, 0, 0), (23.01, -.55, .10, 0), (30, -.55, .10, 0)],
}
YAW_OFF = {'pakpong': [], 'min': [(23.0, 0), (23.01, 0)]}
FACE = {'pakpong': +1, 'min': -1}

def ss(x): x = np.clip(x, 0, 1); return x * x * (3 - 2 * x)
def interp_path(keys, t):
    k = np.array(keys, float); i = np.clip(np.searchsorted(k[:, 0], t, side='right') - 1, 0, len(k) - 2)
    a, b = k[i], k[i + 1]; u = (t - a[0]) / (b[0] - a[0]); w = ss(u) * .55 + np.clip(u, 0, 1) * .45
    return a[1:] + (b[1:] - a[1:]) * w

R = pickle.load(open(WORK + 'clips.pkl', 'rb'))
def clip_at(c, n, ct, hold):
    q, l = R[c]['clips'][n]; m = len(q); L = (m - 1) / 60
    if hold is not None: ct = min(ct, hold)
    if n.endswith('_Loop') or n.endswith('Idle') or n.startswith('St_'): ct = ct % L
    ct = np.clip(ct, 0, L) * 60; i = int(min(ct, m - 2)); f = ct - i
    a, b = q[i], q[i + 1]; b = np.where((a * b).sum(-1, keepdims=True) < 0, -b, b); r = a + (b - a) * f
    return r / np.linalg.norm(r, axis=-1, keepdims=True), l[i] * (1 - f) + l[i + 1] * f
def pose(c, t):
    q = l = None
    for s0, n, c0, sp, bl, hold in SEG[c]:
        if t < s0: break
        q2, l2 = clip_at(c, n, c0 + (t - s0) * sp, hold)
        w = 1. if q is None or bl == 0 else float(ss((t - s0) / bl))
        if w >= 1: q, l = q2, l2
        else:
            q2 = np.where((q * q2).sum(-1, keepdims=True) < 0, -q2, q2); q = q + (q2 - q) * w; q /= np.linalg.norm(q, axis=-1, keepdims=True); l = l + (l2 - l) * w
    return q, l
def root(c, t):
    p = interp_path(PATH[c], t); yaw = math.pi / 2 * FACE[c]
    return p, yaw
def bake(c, ts):
    """คืน quats, hips, root pos, yaw, matrix กระดูกใน world"""
    P = [pose(c, t) for t in ts]; q = np.array([p[0] for p in P]); l = np.array([p[1] for p in P]); rt = [root(c, t) for t in ts]
    M = fk(R[c], q, l); W = np.zeros((len(ts), 4, 4))
    for i, (p, y) in enumerate(rt): W[i] = np.array([[math.cos(y), -math.sin(y), 0, p[0]], [math.sin(y), math.cos(y), 0, p[1]], [0, 0, 1, p[2]], [0, 0, 0, 1]])
    return q, l, np.array([r[0] for r in rt]), np.array([r[1] for r in rt]), W[:, None] @ M
def bone(c, n): return R[c]['bones'].index('J_Bip_' + n)

# ---------- สีหน้า ----------
EXPR = {
 'pakpong': [(0, {}), (8.3, {}), (8.5, {'ALL_Angry': .5}), (13.5, {'ALL_Angry': .35}), (16.5, {'ALL_Angry': .5}), (16.56, {'ALL_Angry': .8, 'EYE_Close': .3, 'MTH_A': .4}), (17.3, {'ALL_Angry': .4}), (18.6, {'ALL_Angry': .4}), (20.5, {'ALL_Angry': 1.0}), (21.3, {'ALL_Angry': 1.0, 'MTH_A': .8}), (23.0, {'ALL_Angry': 1.0, 'MTH_A': .8}), (23.05, {}), (24.5, {}), (27, {'ALL_Fun': .55})],
 'min': [(0, {'ALL_Fun': .4}), (5.0, {'ALL_Fun': .6}), (6.7, {'ALL_Fun': .5, 'ALL_Angry': .4}), (7.3, {'ALL_Angry': .9}), (8.0, {'ALL_Angry': .8, 'MTH_A': .7}), (9.9, {'ALL_Angry': .8, 'MTH_A': .3}), (10.06, {'ALL_Angry': .8}), (10.1, {'ALL_Surprised': .9, 'EYE_Close': .4}), (10.6, {'ALL_Angry': .8}), (12.86, {'ALL_Angry': .8, 'MTH_A': .4}), (12.92, {'ALL_Surprised': 1, 'EYE_Close': .5}), (13.7, {'ALL_Angry': .6}), (14.6, {'ALL_Fun': .6, 'ALL_Angry': .5}),
         (15.8, {'ALL_Angry': 1}), (16.0, {'ALL_Angry': 1, 'MTH_A': 1}), (17.0, {'ALL_Angry': .7}), (18.6, {'ALL_Angry': .5, 'ALL_Fun': .4}), (20.3, {'ALL_Angry': 1}), (21.0, {'ALL_Angry': 1, 'MTH_A': 1}), (23.0, {'ALL_Angry': 1, 'MTH_A': 1}), (23.05, {'EYE_Close': 1}), (24.3, {'EYE_Close': 1}), (24.6, {'ALL_Surprised': .3}), (25.4, {}), (26.0, {'ALL_Joy': .8}), (28, {'ALL_Joy': .9})],
}
BLINK = {'pakpong': [1.2, 3.1, 5.0, 6.4, 14.9, 18.0, 23.8, 26.2], 'min': [.5, 2.4, 5.2, 7.0, 14.2, 18.4, 25.2]}
# บทพูด: (story, ใคร, key ใน voice.json, ซับไทย)
LINES = [(3.0, 'pakpong', 'm1_p1', 'จะเล่นด้วยจนกว่ามือกูจะชา'), (5.35, 'min', 'm1_m1', 'งั้นกูล้มมึงก่อนหน้านั้น!'), (7.55, 'min', 'm1_m2', 'เออ ต้องแบบนี้สิวะ!'),
         (17.65, 'pakpong', 'ult_pakpong', 'หยุดอยู่ตรงนั้น'), (19.0, 'min', 'ult_min', 'เต็มแรงละนะ!'), (25.05, 'pakpong', 'fin_last_pakpong', '...ลุกไหวไหม')]
VOICE = json.load(open(WORK + 'pck/data/voice.json'))['lines']
LIP = {'a': ('MTH_A', .8), 'o': ('MTH_O', .9), 'u': ('MTH_O', .5), 'i': ('MTH_A', .28), 'e': ('MTH_A', .5)}
SHAPES = ['ALL_Fun', 'ALL_Sorrow', 'ALL_Angry', 'ALL_Joy', 'ALL_Surprised', 'EYE_Close', 'MTH_A', 'MTH_O']
def face(c, t):
    K = EXPR[c]; i = max(0, max(j for j, k in enumerate(K) if k[0] <= t)); a = K[i]; b = K[min(i + 1, len(K) - 1)]; u = 0 if a is b else (t - a[0]) / (b[0] - a[0])
    v = {s: a[1].get(s, 0) * (1 - u) + b[1].get(s, 0) * u for s in SHAPES}
    for bt in BLINK[c]: v['EYE_Close'] = max(v['EYE_Close'], max(0, 1 - abs(t - bt) / .09))
    for s0, who, key, _ in LINES:
        if who != c: continue
        x = out_time(t) - out_time(s0); d = VOICE[key]
        if 0 <= x <= d['dur'] + .1:
            prev = 0; v['MTH_A'] *= .2
            for te, ph in d['lip']:
                if x < te:
                    if ph.lower() in LIP: s, amt = LIP[ph.lower()]; e = min(1, (x - prev) / .05, (te - x) / .04 + .35); v[s] = max(v[s], amt * max(0, e))
                    break
                prev = te
    return v

# ---------- กล้อง: (เริ่ม, จบ, loc0, loc1, tgt0, tgt1, lens0, lens1, roll0, roll1) ; tgt เป็นพิกัดหรือชื่อผูกตัวละคร ----------
def V(*a): return np.array(a, float)
SHOTS = [
 (0.0, 2.75, V(2.4, -8.6, 3.6), V(.6, -6.6, 1.35), V(.6, 9, 7.2), V(.4, 0, 1.25), 25, 30, 0, 0),
 (2.75, 5.2, V(-1.42, -.62, 1.50), V(-1.56, -.52, 1.52), V(-2.6, .02, 1.53), V(-2.6, .02, 1.545), 50, 55, .06, .03),
 (5.2, 6.95, V(2.15, -.75, 1.38), V(2.30, -.62, 1.40), V(3.4, .0, 1.47), V(3.4, .0, 1.48), 46, 50, -.08, -.05),
 (6.95, 7.72, V(1.2, -1.5, .45), V(1.35, -1.25, .5), V(3.4, .1, 1.05), V(3.4, 0, 1.1), 28, 26, -.1, -.13),
 (7.72, 8.46, 'chase', None, None, None, 24, 21, .12, .06),
 (8.46, 9.80, 'orbit', (-100, -62), 2.75, 1.25, 34, 34, 0, .04),
 (9.80, 10.40, 'orbit', (-38, -52), 2.3, 1.0, 30, 30, -.10, -.06),
 (10.40, 11.62, 'orbit', (-128, -100), 2.9, .8, 32, 32, .06, .0),
 (11.62, 12.60, 'orbit', (-80, -58), 3.1, 1.5, 32, 34, 0, -.05),
 (12.60, 13.10, 'orbit', (-60, -72), 2.5, .55, 26, 24, .16, .20),
 (13.10, 14.05, V(1.0, -4.6, .75), V(3.2, -4.3, .65), V(1.4, 0, 1.2), V(3.8, 0, .85), 27, 30, .05, 0),
 (14.05, 14.55, V(-.9, -1.75, .5), V(-1.0, -1.85, .55), V(-2.1, 0, 1.12), V(-1.9, 0, .85), 22, 25, -.1, -.06),
 (14.55, 15.12, V(6.2, -1.3, 1.0), V(6.4, -1.5, 1.2), V(1, .3, .75), V(1.5, .2, .9), 23, 23, .08, .10),
 (15.12, 15.86, V(2.8, -4.4, .6), V(1.6, -4.6, .7), V(2.6, 0, 1.9), V(1.0, 0, 2.6), 26, 26, 0, .10),
 (15.86, 16.40, V(-3.5, -1.15, .75), V(-3.3, -1.2, .8), V(.8, 0, 2.3), V(-.2, 0, 1.5), 24, 24, -.12, -.08),
 (16.40, 17.10, V(-1.0, -3.5, 1.0), V(-1.7, -3.9, 1.0), V(-1.1, 0, 1.15), V(-2.1, 0, 1.0), 28, 26, .06, .02),
 (17.10, 17.58, V(-3.6, -2.7, .55), V(-3.9, -2.4, .6), V(-4.7, 0, .8), V(-5.1, 0, .95), 28, 30, -.05, -.02),
 (17.58, 18.92, V(-4.45, -.50, 1.42), V(-4.60, -.42, 1.45), V(-5.12, .0, 1.50), V(-5.13, .0, 1.50), 50, 56, .05, .08),
 (18.92, 20.28, V(.55, -.62, 1.22), V(.72, -.50, 1.24), V(1.44, 0, 1.40), V(1.45, 0, 1.40), 42, 48, -.10, -.14),
 (20.28, 21.24, V(-1.6, -7.0, 1.5), V(-1.2, -4.6, 1.15), V(-1.7, 0, 1.2), V(-1.15, 0, 1.15), 26, 28, 0, 0),
 (21.24, 23.0, V(-1.12, -3.1, 1.1), V(-1.12, -4.8, 1.6), V(-1.12, 0, 1.2), V(-1.12, 0, 1.4), 28, 24, .04, -.05),
 (23.0, 25.0, V(.2, -5.4, 2.9), V(-.3, -4.3, 1.9), V(-.9, .8, .9), V(-.95, .5, .8), 28, 31, 0, 0),
 (25.0, 25.95, V(-.42, -.95, .85), V(-.48, -.90, .88), V(-1.62, 0, 1.42), V(-1.58, 0, 1.42), 32, 34, -.05, -.04),
 (25.95, 28.5, V(-.1, -3.3, .9), V(.4, -5.6, 2.2), V(-1.1, .2, .9), V(-1.0, 3, 1.9), 34, 28, 0, 0),
]
# แรงสั่นกล้อง (story, แรง, ยาว)
SHAKE = [(8.62, .02, .2), (9.20, .015, .2), (10.07, .05, .3), (10.62, .04, .25), (11.30, .06, .35), (12.89, .13, .5), (13.95, .04, .4), (14.38, .05, .8), (16.52, .14, .7), (18.75, .012, 1.6), (21.36, .11, 1.7)]
def camera(t, fi):
    sh = next((s for s in SHOTS if s[0] <= t < s[1]), SHOTS[-1]); u = (t - sh[0]) / (sh[1] - sh[0]); e = u * .5 + ss(u) * .5
    lens = sh[6] + (sh[7] - sh[6]) * e; roll = sh[8] + (sh[9] - sh[8]) * e
    p, _ = root('pakpong', t); m, _ = root('min', t)
    if isinstance(sh[2], str) and sh[2] == 'chase': loc = m + V(-2.1 + .5 * e, -1.35, .75); tg = m + V(-.05, 0, 1.1)
    elif isinstance(sh[2], str):
        a0, a1 = sh[3]; a = math.radians(a0 + (a1 - a0) * e); mid = (p + m) / 2; mid[0] = np.clip(mid[0], -2.6, .3); loc = mid + V(math.cos(a) * sh[4], math.sin(a) * sh[4], sh[5]); tg = mid + V(0, 0, 1.12); tg[2] = 1.12
    else: loc = sh[2] + (sh[3] - sh[2]) * e; tg = sh[4] + (sh[5] - sh[4]) * e
    o = fi / FPS; loc = loc + V(math.sin(o * 1.7), math.cos(o * 1.3 + 1), math.sin(o * 2.1 + 2)) * .008      # มือถือกล้องเบา ๆ
    for s0, amp, d in SHAKE:
        x = out_time(t) - out_time(s0) + (fi / FPS - out_time(t))
        if 0 <= x < d: k = amp * (1 - x / d) ** 2; r = np.random.default_rng(fi).uniform(-1, 1, 4); loc = loc + r[:3] * k * .5; tg = tg + r[[1, 2, 0]] * k; roll += r[3] * k * .25
    return loc, tg, lens, roll

if __name__ == '__main__':
    print('เฟรม', NF, 'วินาที', NF / FPS)
    chest = lambda c, t: bake(c, [t])[4][0][bone(c, 'C_Chest')][:3, 3]
    for t, a, b_, d in [(8.76, 'min', 'L_Hand', 'pakpong'), (9.21, 'min', 'R_Hand', 'pakpong'), (9.76, 'min', 'R_Hand', 'pakpong'), (10.07, 'pakpong', 'R_Hand', 'min'), (10.62, 'pakpong', 'R_Hand', 'min'), (11.30, 'min', 'R_Foot', 'pakpong'), (12.20, 'min', 'L_Foot', 'pakpong'), (12.89, 'pakpong', 'R_Foot', 'min'), (16.52, 'min', 'R_Hand', 'pakpong'), (21.36, 'min', 'R_Hand', 'pakpong'), (21.36, 'pakpong', 'R_Hand', 'min')]:
        h = bake(a, [t])[4][0][bone(a, b_)][:3, 3]; c = chest(d, t); print(f'{t:.2f} {a:8s}{b_:7s} hand {np.round(h,2)}  {d} chest {np.round(c,2)}  gap_x {abs(h[0]-c[0]):.2f} root {np.round(root(a,t)[0],2)}')
