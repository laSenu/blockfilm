"""All sound is synthesised here: effects, ambience and music. Nothing to download, nothing to license."""
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve
SR = 44100; rng = np.random.default_rng(11)
def T(d): return np.arange(int(d * SR)) / SR
def f(x, lo=None, hi=None, o=2):
    if lo and hi: return sosfilt(butter(o, [lo, min(hi, 20000)], "band", fs=SR, output="sos"), x)
    if lo: return sosfilt(butter(o, lo, "high", fs=SR, output="sos"), x)
    return sosfilt(butter(o, min(hi, 20000), "low", fs=SR, output="sos"), x) if hi else x
def R(d): return rng.standard_normal(int(d * SR))
def ton(fr, d, k=6, ob=((1, 1), (2, .3), (3, .12))): t = T(d); return sum(a * np.sin(2 * np.pi * fr * m * t) for m, a in ob) * np.exp(-k * t) * np.minimum(1, t / .003)
def ns(d, lo, hi, k=0): t = T(d); return f(R(d), lo, hi) * np.exp(-k * t)
def plop(fr=180, d=.16): t = T(d); return np.sin(2 * np.pi * np.cumsum(fr * (1 + 1.6 * np.exp(-t * 60))) / SR) * np.exp(-t * 26)
def wh(d=.4, lo=400, hi=3500): t = T(d); return ns(d, lo, hi) * np.sin(np.pi * t / d) ** 2
def mixd(*p):
    n = max(int(a * SR) + len(x) for a, x, _ in p); z = np.zeros(n)
    for a, x, g in p: i = int(a * SR); z[i:i + len(x)] += x * g
    return z
def boom(): x = T(1.1); return np.sin(2 * np.pi * np.cumsum(38 + 70 * np.exp(-x * 22)) / SR) * np.exp(-x * 4.2) + .25 * ns(1.1, 80, 900, 12)
def rumble(d=2.2): t = T(d); return f(R(d), 28, 170, 3) * np.sin(np.pi * t / d) ** .7 * (1 + .5 * np.sin(2 * np.pi * 7 * t)) * 1.6
def roar(d=1.7): t = T(d); e = np.minimum(1, t / .12) * np.minimum(1, (d - t) / .7); w = np.sin(2 * np.pi * np.cumsum(62 + 26 * np.sin(np.pi * t / d) + 9 * f(R(d), hi=30) * 8) / SR); return np.tanh((w * 1.6 + np.sign(w) * .5 + f(R(d), 200, 1500) * .9) * 2) * e * (.7 + .3 * np.sin(2 * np.pi * 27 * t))
SFX = dict(
 rumble=rumble, roar=roar, drop=lambda: (lambda t: np.sin(2 * np.pi * np.cumsum(30 + 150 * np.exp(-t * 2.6)) / SR) * np.exp(-t * 1.7))(T(1.8)), flyby=lambda: (lambda t: f(R(1.5), 250, 5200) * np.exp(-((t - .8) / .26) ** 2) + .3 * f(R(1.5), 60, 300) * np.exp(-((t - .8) / .4) ** 2))(T(1.5)),
 gust=lambda: wh(1.3, 200, 1500), stomp=lambda: mixd((0, boom(), .8), (0, ns(.5, 90, 1400, 12), .6), *[(rng.uniform(.08, .5), ns(.05, 500, 3500, 60), .10) for _ in range(8)]), snap=lambda: mixd((0, ns(.02, 1500, 9000, 180), .8), (.004, plop(900, .05), .3)), inhale=lambda: (lambda t: f(R(.7), 500, 6000) * (t / .7) ** 2.6)(T(.7)),
 pop=lambda: mixd((0, plop(420, .1), .8), (.01, plop(700, .06), .3)), whoosh=lambda: wh(.42), swish=lambda: wh(.2, 900, 6500) * .8, ding=lambda: mixd((0, ton(1319, 1.2, 3.6), .3), (.08, ton(1760, 1.4, 3.4), .3)),
 boom=boom, click=lambda: mixd((0, ns(.012, 1800, 7000, 160), .7), (.05, ns(.01, 1200, 5000, 200), .4)), knock=lambda: mixd(*[(i * .17, plop(150, .12) + .5 * ns(.12, 300, 1800, 60), .8) for i in range(3)]),
 door=lambda: mixd((0, np.sin(2 * np.pi * np.cumsum(210 + 60 * np.sin(2 * np.pi * 9 * T(.55)) + 90 * T(.55)) / SR) * np.sin(np.pi * T(.55) / .55) ** 2, .10), (.0, ns(.03, 800, 4000, 80), .5), (.6, plop(90, .2) + .5 * ns(.2, 150, 1500, 30), .9)),
 thud=lambda: plop(80, .24) + .4 * ns(.24, 100, 900, 26), splash=lambda: mixd((0, ns(.7, 400, 7000, 7), .5), (.05, plop(300, .1), .4), (.18, plop(500, .08), .3), (.28, plop(410, .08), .25)),
 coin=lambda: mixd((0, ton(1976, .1, 14), .3), (.08, ton(2637, .7, 6), .35)), sparkle=lambda: mixd(*[(i * .055, ton(2093 * 2 ** (q / 12), .5, 9, ((1, 1), (2.7, .2))), .12) for i, q in enumerate((0, 4, 7, 12, 16, 19))]),
 riser=lambda: (lambda t: (f(R(1.6), 700, 9000) * (t / 1.6) ** 2.2 + .25 * np.sin(2 * np.pi * np.cumsum(180 + 900 * (t / 1.6) ** 2) / SR) * (t / 1.6) ** 2) * .5)(T(1.6)), tick=lambda: mixd((0, ns(.02, 2000, 7000, 170), .5), (.5, ns(.02, 1500, 5000, 170), .4)),
 paper=lambda: mixd((0, ns(.1, 1800, 7500, 28), .5), (.06, ns(.07, 2500, 8000, 50), .4)), bell=lambda: mixd(*[(i * .36, ton(q, 1.2, 3.4, ((1, 1), (2, .35), (3, .15), (4.2, .08))), .28) for i, q in enumerate((1318, 1047))]),
 buzz=lambda: mixd(*[(i * .34, (np.sign(np.sin(2 * np.pi * 148 * T(.22))) * .4 + np.sin(4 * np.pi * 148 * T(.22))) * np.minimum(1, T(.22) / .02) * np.minimum(1, (.22 - T(.22)) / .03), .12) for i in range(2)]),
 crash=lambda: mixd((0, ns(.9, 500, 9000, 6), .5), (0, plop(70, .3), .8), *[(rng.uniform(.03, .5), ton(rng.uniform(1800, 5200), .12, 28), .10) for _ in range(14)]), boing=lambda: (lambda x: np.sin(2 * np.pi * (210 * x + 3.2 * np.sin(2 * np.pi * 13 * x) * np.exp(-x * 4))) * np.exp(-x * 7) * .4)(T(.5)),
 scare=lambda: mixd((0, boom(), .9), (0, sum(np.sin(2 * np.pi * q * T(1.3)) for q in (311, 330, 466, 494, 698)) * np.exp(-T(1.3) * 2.6) * np.minimum(1, T(1.3) / .01), .09)), heart=lambda: mixd((0, plop(58, .2), .9), (.26, plop(52, .2), .7)), step=lambda: plop(rng.uniform(98, 122), .09) * .32 + ns(.09, 500, 3500, 55) * .2, step_in=lambda: plop(rng.uniform(120, 150), .07) * .35 + ns(.07, 900, 4500, 70) * .14)
def ambience(kind, d, night):
    """background of a place (sound= in places): outside forest city room hall sea wind rain fire space crowd spooky none"""
    n = int(d * SR) + 1; z = np.zeros(n); t0 = np.arange(n) / SR; wv = lambda fr, a=.5, p=0.: 1 - a + a * np.sin(2 * np.pi * fr * t0 + p)
    def add(t, x, g):
        i = int(t * SR); x = x[:max(0, n - i)]; z[i:i + len(x)] += x * g
    if kind == "none": return z
    if kind == "room": return f(rng.standard_normal(n), 90, 420) * .010
    if kind == "hall": return f(rng.standard_normal(n), 60, 260) * .016 * wv(.07, .3)
    if kind == "space": return f(rng.standard_normal(n), 30, 120) * .03 * wv(.09, .4) + .004 * np.sin(2 * np.pi * 55 * t0) * wv(.13)
    if kind == "sea": return f(rng.standard_normal(n), 120, 2600) * .034 * wv(.13, .48) ** 2 + f(rng.standard_normal(n), 60, 300) * .014
    if kind == "wind": return f(rng.standard_normal(n), 180, 700) * .03 * wv(.17, .45) * wv(.41, .3, 1.)
    if kind == "rain": return f(rng.standard_normal(n), 900, 9000) * .022 + f(rng.standard_normal(n), 100, 500) * .010
    if kind == "crowd":
        for q in range(9): z += f(rng.standard_normal(n), 220 + 60 * q, 420 + 110 * q) * .006 * wv(rng.uniform(1.4, 3.6), .5, q) * wv(rng.uniform(.1, .4), .4, q * 2)
        return z
    z += f(rng.standard_normal(n), 200, 900) * (.006 + .004 * np.sin(2 * np.pi * .11 * np.arange(n) / SR))
    if night:
        t = 0
        while t < d: x = T(.05); [add(t + k * .06, np.sin(2 * np.pi * 4300 * x) * np.sin(np.pi * x / .05), .010) for k in range(3)]; t += rng.uniform(.55, .9)
        if kind == "spooky":
            t = 3.
            while t < d: x = T(1.0); add(t, np.sin(2 * np.pi * np.cumsum(390 - 40 * x) / SR) * np.sin(np.pi * x) ** 2, .035); t += rng.uniform(7, 11)
    elif kind in ("outside", "forest"):
        t = .4
        while t < d: q = rng.uniform(2600, 4200); x = T(.09); [add(t + k * .12, np.sin(2 * np.pi * np.cumsum(q + 900 * np.sin(np.pi * x / .09)) / SR) * np.sin(np.pi * x / .09) ** 2, .016) for k in range(rng.integers(2, 5))]; t += rng.uniform(1.2, 3.2)
    if kind == "city": z += f(rng.standard_normal(n), 60, 260) * .014 * wv(.11, .3)
    if kind == "fire":
        for t in np.cumsum(rng.exponential(.16, int(d / .16))): add(min(t, d - .05), ns(.02, 1200, 6000, 200), rng.uniform(.03, .10))
    return z
# ---------------------------------------------------------------- music: 126/min, one bar = 1.905 s
hz = lambda m: 440 * 2 ** ((m - 69) / 12); Q = 60 / 126 / 4
def env(t, d, a=.003): return np.minimum(1, t / a) * np.minimum(1, np.maximum(0, (d - t) / .02))
def mar(m, d=.42): t = T(d); a = hz(m); return (np.sin(2 * np.pi * a * t) + .42 * np.sin(4 * np.pi * a * t) * np.exp(-t * 12) + .16 * np.sin(8 * np.pi * a * t) * np.exp(-t * 26)) * np.exp(-t * 8.5) * env(t, d, .004)
def piz(m, d=.24): t = T(d); a = hz(m); return sum(np.sin(2 * np.pi * a * j * t) * np.exp(-t * (16 + 7 * j)) / j for j in range(1, 8)) * env(t, d) * 1.25
def pad(ms, d): t = T(d); return f(sum(np.sin(2 * np.pi * hz(m) * q * k * t + k) / k for m in ms for k in range(1, 6) for q in (.997, 1.003)), 150, 1300) * np.minimum(1, t / .5) * np.minimum(1, (d - t).clip(0) / .5)
def bas(m, d): t = T(d); a = hz(m); return np.tanh((np.sin(2 * np.pi * a * t) + .5 * np.sin(4 * np.pi * a * t) * np.exp(-t * 8) + .28 * np.sin(6 * np.pi * a * t) * np.exp(-t * 18)) * 1.2) * env(t, d, .004) * np.exp(-t * 2.2)
KI = lambda: np.sin(2 * np.pi * np.cumsum(50 + 120 * np.exp(-T(.24) * 38)) / SR) * np.exp(-T(.24) * 12) * env(T(.24), .24)
SN = lambda: (f(R(.1), 1300, 4200) * np.exp(-T(.1) * 55)) * env(T(.1), .1); SH = lambda: f(R(.07), 6000, 11000) * np.sin(np.pi * T(.07) / .07) ** 2
CH = dict(tropic=((36, (59, 60, 64, 67)), (38, (57, 59, 62, 66)), (40, (59, 62, 64, 67)), (43, (59, 62, 66, 67)), (40, (59, 62, 64, 67)), (45, (57, 61, 64, 67)), (36, (59, 60, 64, 67)), (47, (57, 59, 63, 66))),
          mystery=((40, (59, 62, 64, 67)), (36, (59, 60, 64, 67)), (45, (57, 60, 64, 69)), (47, (57, 59, 63, 66))), calm=((36, (60, 64, 67, 71)), (45, (57, 60, 64, 67)), (41, (57, 60, 64, 65)), (43, (59, 62, 65, 67))))
CH['epic'] = ((38, (50, 57, 62, 65)), (34, (50, 53, 58, 65)), (41, (48, 53, 57, 65)), (36, (48, 55, 60, 64))); CH['groove'] = ((45, (57, 60, 64, 67)), (41, (57, 60, 65, 69)), (38, (57, 60, 62, 65)), (43, (59, 62, 65, 67)))
ME = {0: ((0, 76), (3, 79), (6, 83), (10, 79)), 1: ((0, 81), (4, 78), (8, 74)), 2: ((0, 79), (3, 76), (6, 74), (10, 71)), 3: ((0, 74), (4, 76), (8, 79)), 4: ((0, 71), (3, 74), (6, 76)), 5: ((2, 73), (6, 76)), 6: ((0, 72), (3, 76), (6, 79)), 7: ((2, 75), (6, 78), (10, 81))}
def music(style, d):
    n = int(d * SR); z = np.zeros((n + SR * 3, 2)); fo = CH[style]
    def pu(k, x, g, p=0.):
        i = int((k * Q + (Q * .14 if k % 2 else 0)) * SR)
        if i < n: x = x[:len(z) - i]; z[i:i + len(x), 0] += x * g * np.cos((p + 1) * np.pi / 4) * 1.41; z[i:i + len(x), 1] += x * g * np.sin((p + 1) * np.pi / 4) * 1.41
    for k in range(int(d / Q) + 1):
        bar, q = divmod(k, 16); r, no = fo[bar % len(fo)]; teil = bar // 4 % 4
        if style == "tropic":
            if q in (0, 3, 6, 10, 12): [pu(k, mar(m), .075, (j - 1.5) * .28) for j, m in enumerate(no)]
            for b, o, l in ((0, 0, .3), (6, 0, .2), (10, 7, .2)):
                if b == q: pu(k, bas(r + o - (12 if r + o > 50 else 0), l), .19)
            if teil != 2:
                if q % 4 == 0: pu(k, KI(), .2)
                if q in (4, 12): pu(k, SN(), .15, .08)
                if q % 4 == 2: pu(k, SH(), .09, .3)
            if teil in (1, 3): [pu(k, mar(m), .11, .12) for b, m in ME[bar % 8] if b == q]
        elif style == "epic":
            if q % 2 == 0: pu(k, bas(r + (12 if q % 8 == 6 else 0), .17), (.17 if q % 4 == 0 else .10) * (.7 + .3 * (teil > 0)))
            if q == 0: pu(k, pad([m + (12 if teil > 1 else 0) for m in no], 16 * Q + .4), .030)
            if teil and q in (0, 6, 12): [pu(k, piz(m + 12, .4), .06, (j - 1.5) * .3) for j, m in enumerate(no)]
            if teil and q in (0, 3, 8, 11, 14): pu(k, KI(), .26)
            if teil > 1 and q % 2: pu(k, SH(), .05, .4)
        elif style == "groove":
            for b, o, l in ((0, 0, .26), (3, 12, .1), (6, 0, .2), (11, 7, .12), (14, 10, .12)):
                if b == q: pu(k, bas(r + o - 12, l), .24)
            if q in (0, 7, 8): pu(k, KI(), .24)
            if q in (4, 12): pu(k, SN(), .20)
            if q % 2 == 0: pu(k, SH(), .06, .3)
            if teil and q in (2, 5, 10): [pu(k, piz(m, .16), .055, (j - 1.5) * .3) for j, m in enumerate(no)]
        elif style == "mystery":
            if q in (2, 7, 10): pu(k, piz(no[(0, 2, 1)[(2, 7, 10).index(q)]]), .13, .3)
            if q in (0, 8): pu(k, bas(r - (12 if r > 45 else 0), .34), .16)
            if q == 0: pu(k, pad([m - 12 for m in no[:3]], 16 * Q + .4), .018)
            if teil in (1, 3) and q in (4, 14): pu(k, mar(no[3] + 12, .8), .06, -.4)
            if q % 8 == 4: pu(k, SH(), .05, -.3)
        else:
            if q == 0: pu(k, pad(no, 16 * Q + .4), .022); pu(k, bas(r, .8), .10)
            if q in (0, 4, 6, 10, 14): pu(k, mar(no[(0, 1, 3, 2, 1)[(0, 4, 6, 10, 14).index(q)]] + 12, .9), .085, (-.3, .3)[q // 2 % 2])
    ir = np.stack([f(R(.7), 500, 5000) * np.exp(-T(.7) * 9) for _ in (0, 1)], 1); ir /= np.sqrt((ir ** 2).sum(0)); z = z + np.stack([fftconvolve(f(z[:, c], 250), ir[:, c])[:len(z)] for c in (0, 1)], 1) * .18
    z = np.stack([f(z[:n, c], 38, 13500) for c in (0, 1)], 1); w = min(int(.05 * SR), n // 2); z[:w] *= np.linspace(0, 1, w)[:, None]; z[-w:] *= np.linspace(1, 0, w)[:, None]; return z
def band(x, g=1.):  # duck curve from the voice: 1 = silent voice
    e = np.sqrt(f(np.asarray(x) ** 2, hi=6).clip(0)); return 1 - .62 * np.clip(e / .05, 0, 1)
