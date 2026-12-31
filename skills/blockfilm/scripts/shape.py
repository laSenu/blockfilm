"""BlockFilm shape: build your own 3D models with numpy only (no Blender, no upload). They look modelled, not stacked from blocks:
round edges, smooth curves, painted light and shade in the corners.

A file in models/ (any name) looks like this:      then:  bf.py model            -> models.jpg + usable as BF.put("Lamp", ...)
    from shape import *
    m = Model("Lamp")                                   # front = +z, foot at y = 0, 1 stud = 1, a person is 5.2 high
    m.box((0,.2,0), (2,.4,2), "#4a4e60", r=.12)
    m.tube([(0,.4,0),(0,5,0),(.8,6,0)], .12, "#4a4e60", smooth=2)
    m.lathe([(.9,0),(.5,1.1),(0,1.1)], "#ffffff", at=(.8,5.2,0), tint=True)      # tint=True: BF.put(..., {tint=C(..)}) colours this part
"""
import math, struct, os, json, zlib
import numpy as np
ALL = []
# ---------------------------------------------------------------- small helpers
def rgb(c): return np.array([int(c.lstrip("#")[i:i + 2], 16) for i in (0, 2, 4)] if isinstance(c, str) else c, float)
def unit(v): v = np.asarray(v, float); return v / np.maximum(np.linalg.norm(v, axis=-1, keepdims=True), 1e-9)
def rot(x=0, y=0, z=0):
    a, b, c = np.radians([x, y, z]); S, K = math.sin, math.cos
    return np.array([[K(b), 0, S(b)], [0, 1, 0], [-S(b), 0, K(b)]]) @ np.array([[1, 0, 0], [0, K(a), -S(a)], [0, S(a), K(a)]]) @ np.array([[K(c), -S(c), 0], [S(c), K(c), 0], [0, 0, 1]])
def noise(p, freq=1., seed=0):
    """soft waves between about -1 and 1, for colours and uneven surfaces"""
    r = np.random.default_rng(seed); p = np.asarray(p, float); t = np.zeros(len(p))
    for k in range(5): t += np.sin(p @ unit(r.normal(size=p.shape[1])) * freq * (1 + .35 * k) + r.uniform(0, 6.28)) / (1 + .4 * k)
    return t / 2.6
def ramp(t, colors):
    """0..1 -> colour from a list dark ... light. Shift the hue on the way: shade towards blue, light towards yellow"""
    s = np.array([rgb(c) for c in colors]); x = np.clip(t, 0, 1) * (len(s) - 1); i = np.minimum(x.astype(int), len(s) - 2); f = (x - i)[:, None]; return s[i] * (1 - f) + s[i + 1] * f
def shades(c, dark=.55, light=1.3):
    """four tones of one colour with moving hue, for ramp()"""
    c = rgb(c); return [c * dark * np.array([.82, .92, 1.16]), c * (dark + 1) / 2 * np.array([.94, .98, 1.05]), c, np.minimum(255, c * light * np.array([1.05, 1.02, .88]))]
def cut_polygon(P):
    """polygon -> triangles (ear clipping)"""
    P = np.asarray(P, float); I = list(range(len(P))); T = []; ar = lambda a, b, c: (P[b][0] - P[a][0]) * (P[c][1] - P[a][1]) - (P[b][1] - P[a][1]) * (P[c][0] - P[a][0]); s = 1 if sum(P[i - 1][0] * P[i][1] - P[i][0] * P[i - 1][1] for i in I) > 0 else -1
    while len(I) > 3:
        for k in range(len(I)):
            a, b, c = I[k - 1], I[k], I[(k + 1) % len(I)]
            if ar(a, b, c) * s > 1e-9 and not any(ar(a, b, q) * s > -1e-9 and ar(b, c, q) * s > -1e-9 and ar(c, a, q) * s > -1e-9 for q in I if q not in (a, b, c)): T.append((a, b, c)); I.pop(k); break
        else: I.pop(0) if len(I) > 3 else None
    return np.array(T + [tuple(I)])
# ---------------------------------------------------------------- distance functions for soft free forms (m.blob)
def capsule(a, b, r, r2=None):
    a, b = np.array(a, float), np.array(b, float); r2 = r if r2 is None else r2
    def f(p): t = np.clip(((p - a) @ (b - a)) / max((b - a) @ (b - a), 1e-9), 0, 1); return np.linalg.norm(p - a - t[:, None] * (b - a), axis=1) - (r + (r2 - r) * t)
    f.lo, f.hi = np.minimum(a - r, b - r2), np.maximum(a + r, b + r2); return f
def ellipsoid(c, g, R=None):
    c, g = np.array(c, float), np.array(g, float)
    def f(p): q = p - c; q = q if R is None else q @ R; a = np.linalg.norm(q / g, axis=1); b = np.linalg.norm(q / g ** 2, axis=1); return a * (a - 1) / np.maximum(b, 1e-9)
    f.lo, f.hi = c - g.max(), c + g.max(); return f
def roundbox(c, g, r=.2, R=None):
    c, h = np.array(c, float), np.array(g, float) / 2 - r
    def f(p): q = p - c; q = q if R is None else q @ R; d = np.abs(q) - h; return np.linalg.norm(np.maximum(d, 0), axis=1) + np.minimum(d.max(1), 0) - r
    k = np.linalg.norm(np.array(g, float)) / 2; f.lo, f.hi = c - k, c + k; return f
def melt(fs, k=.3):
    """several forms flow into each other like clay (k = how soft)"""
    def f(p):
        d = fs[0](p)
        for g in fs[1:]: e = g(p); h = np.clip(.5 + .5 * (e - d) / k, 0, 1); d = e * (1 - h) + d * h - k * h * (1 - h)
        return d
    f.lo, f.hi = np.min([g.lo for g in fs], 0), np.max([g.hi for g in fs], 0); return f
def carve(a, b, k=.1):
    """a without b (mouth, window, cave)"""
    def f(p): x, y = a(p), -b(p); h = np.clip(.5 - .5 * (x - y) / k, 0, 1); return x * (1 - h) + y * h + k * h * (1 - h)
    f.lo, f.hi = a.lo, a.hi; return f
# ---------------------------------------------------------------- the model
class Model:
    """collects shapes. move(pos, turn) = everything after it is placed there. ao = how far corners darken each other (0 = off, use it for flat ground)"""
    def __init__(s, name, ao=2.2, ground=True): s.name, s.ao, s.ground = name, ao, ground; s.L = []; s.t, s.R = np.zeros(3), np.eye(3); ALL.append(s)
    def move(s, pos=(0, 0, 0), turn=(0, 0, 0)): s.t, s.R = np.array(pos, float), rot(*turn); return s
    def add(s, v, n, f, col, tint=False, glow=0.):
        """raw triangles: points, normals, faces (3 or 4 corners), one colour or one per point"""
        v, n, f = np.asarray(v, float), np.asarray(n, float), np.asarray(f, int)
        if f.shape[1] == 4: f = np.concatenate([f[:, [0, 1, 2]], f[:, [0, 2, 3]]])
        x = np.cross(v[f[:, 1]] - v[f[:, 0]], v[f[:, 2]] - v[f[:, 0]]); k = np.linalg.norm(x, axis=1) > 1e-7; f, x = f[k], x[k]; m = (x * n[f].mean(1)).sum(1) < 0; f[m] = f[m][:, ::-1]
        c = rgb(col) if isinstance(col, str) else np.asarray(col, float); c = np.tile(c, (len(v), 1)) if c.ndim == 1 else c; s.L.append((v @ s.R.T + s.t, unit(n @ s.R.T), c, f, np.full(len(v), float(glow)), bool(tint))); return s
    def _r(s, V, N, F, C, at, turn, tint, glow):
        if any(turn): R = rot(*turn); V, N = V @ R.T, N @ R.T
        return s.add(V + np.array(at, float), N, F, C, tint, glow)
    def box(s, at, size, col, r=.12, seg=1, turn=(0, 0, 0), tint=False, glow=0., grid=0):
        """box with round edges (r). seg=2,3 = softer (cushion: r = .35 x thinnest side, seg=3). grid = split big faces so shade can fall on them"""
        h = np.array(size, float) / 2; r = max(1e-4, min(r, h.min() * .98)); V, N, F = [], [], []; k0 = 0
        for ax in range(3):
            for sg in (-1, 1):
                u, w = (ax + 1) % 3, (ax + 2) % 3
                def line(H):
                    a = np.linspace(-math.pi / 4, 0, seg + 1) if r > 1e-3 else np.array([0.]); k = max(1, int(math.ceil(2 * (H - r) / grid))) if grid else 1
                    return [(-(H - r), x) for x in a] + [(-(H - r) + 2 * (H - r) * i / k, 0.) for i in range(1, k)] + [(H - r, -x) for x in a[::-1]]
                U, W = np.array(line(h[u])), np.array(line(h[w])); a, b = len(U), len(W); g, q = [x.ravel() for x in np.meshgrid(range(a), range(b), indexing="ij")]; n, p = np.zeros((g.size, 3)), np.zeros((g.size, 3))
                n[:, u], n[:, w], n[:, ax] = np.tan(U[g, 1]), np.tan(W[q, 1]), sg; n = unit(n); p[:, u], p[:, w], p[:, ax] = U[g, 0], W[q, 0], sg * (h[ax] - r); i = (np.arange(a - 1)[:, None] * b + np.arange(b - 1)).ravel()
                F.append(np.stack([i, i + 1, i + b + 1, i + b], 1) + k0); V.append(p + n * r); N.append(n); k0 += len(p)
        return s._r(np.concatenate(V), np.concatenate(N), np.concatenate(F), col, at, turn, tint, glow)
    def lathe(s, prof, col, at=(0, 0, 0), n=24, turn=(0, 0, 0), arc=360, edge=38, cols=None, tint=False, glow=0.):
        """turned on the y axis: prof = [(radius, y), ...] from bottom to top. Vase, lamp, wheel, dome, column, plate, bell"""
        P = np.array(prof, float); d = P[1:] - P[:-1]; sn = unit(np.stack([d[:, 1], -d[:, 0]], 1)); V, N, F, C = [], [], [], []; k0 = 0; a = np.radians(np.linspace(0, arc, n + 1)); ca, sa = np.cos(a), np.sin(a); g = math.cos(math.radians(edge))
        for k in range(len(d)):
            if np.linalg.norm(d[k]) < 1e-6: continue
            x = unit(sn[k - 1] + sn[k]) if k > 0 and sn[k - 1] @ sn[k] > g else sn[k]; y = unit(sn[k + 1] + sn[k]) if k < len(d) - 1 and sn[k + 1] @ sn[k] > g else sn[k]
            for (r, h), nn in ((P[k], x), (P[k + 1], y)): V.append(np.stack([r * ca, np.full(n + 1, h), r * sa], 1)); N.append(np.stack([nn[0] * ca, np.full(n + 1, nn[1]), nn[0] * sa], 1)); C.append(np.tile(rgb(cols[k] if cols else col), (n + 1, 1)))
            i = np.arange(n); F.append(np.stack([i, i + 1, i + n + 2, i + n + 1], 1) + k0); k0 += 2 * (n + 1)
        return s._r(np.concatenate(V), np.concatenate(N), np.concatenate(F), np.concatenate(C), at, turn, tint, glow)
    def rod(s, a, b, r, col, r2=None, n=16, bevel=.06, tint=False, glow=0.):
        """straight round bar from a to b, may get thinner (r2)"""
        a, b = np.array(a, float), np.array(b, float); L = np.linalg.norm(b - a); y = (b - a) / L; r2 = r if r2 is None else r2; f = min(bevel, L * .45, r * .9, max(r2, .01) * .9); x = unit(np.cross([1., 0, 0] if abs(y[0]) < .8 else [0, 0, 1.], y)); R = np.stack([x, y, np.cross(x, y)], 1); o, q = s.t, s.R; s.t, s.R = q @ a + o, q @ R
        s.lathe([(0, 0), (r - f, 0), (r, f), (r2, L - f), (r2 - f, L), (0, L)], col, n=n, tint=tint, glow=glow); s.t, s.R = o, q; return s
    def tube(s, pts, r, col, n=10, smooth=0, closed=False, radii=None, tint=False, glow=0.):
        """round tube through points (cable, handle, branch, neon sign, hose). radii = [thick, ..., thin] along the way"""
        P = np.array(pts, float)
        for _ in range(smooth):
            Q = [] if closed else [P[0]]
            for i in range(len(P) - (0 if closed else 1)): a, b = P[i], P[(i + 1) % len(P)]; Q += [a * .75 + b * .25, a * .25 + b * .75]
            P = np.array(Q if closed else Q + [P[-1]])
        m = len(P); T = unit(np.roll(P, -1, 0) - np.roll(P, 1, 0)) if closed else unit(np.gradient(P, axis=0)); R = np.full(m, r) if radii is None else np.interp(np.linspace(0, 1, m), np.linspace(0, 1, len(radii)), radii); x = unit(np.cross(T[0], [0, 1, .01] if abs(T[0][1]) < .9 else [1, 0, .01])); V, N, F = [], [], []; a = np.linspace(0, 2 * math.pi, n + 1)
        for i in range(m): x = unit(x - T[i] * (x @ T[i])); y = np.cross(T[i], x); q = np.cos(a)[:, None] * x + np.sin(a)[:, None] * y; N.append(q); V.append(P[i] + q * R[i])
        for i in range(m if closed else m - 1): j = np.arange(n); b = ((i + 1) % m) * (n + 1); F.append(np.stack([i * (n + 1) + j, i * (n + 1) + j + 1, b + j + 1, b + j], 1))
        s.add(np.concatenate(V), np.concatenate(N), np.concatenate(F), col, tint, glow)
        if not closed:
            for e, g in ((0, -1), (m - 1, 1)): j = np.arange(n); s.add(np.vstack([V[e][:-1], P[e]]), np.tile(T[e] * g, (n + 1, 1)), np.stack([j, (j + 1) % n, np.full(n, n)], 1), col, tint, glow)
        return s
    def ball(s, at, size, col, n=16, turn=(0, 0, 0), tint=False, glow=0.):
        """ball or egg: size = radius or (rx, ry, rz)"""
        m = max(6, n * 5 // 8); A, U = np.meshgrid(np.linspace(-math.pi / 2, math.pi / 2, m + 1), np.linspace(0, 2 * math.pi, n + 1), indexing="ij"); d = np.stack([np.cos(A) * np.cos(U), np.sin(A), np.cos(A) * np.sin(U)], 2).reshape(-1, 3); g = np.ones(3) * np.array(size, float); i = (np.arange(m)[:, None] * (n + 1) + np.arange(n)).ravel()
        return s._r(d * g, unit(d / g), np.stack([i, i + 1, i + n + 2, i + n + 1], 1), col, at, turn, tint, glow)
    def plate(s, outline, y0, y1, col, bevel=0., at=(0, 0, 0), turn=(0, 0, 0), tint=False, glow=0.):
        """any outline [(x, z), ...] with thickness: sign, star, leaf, arrow, letter, gable. turn=(90,0,0) stands it up facing the front"""
        P = np.array(outline, float); P = P[::-1] if ((P[:, 0] * np.roll(P[:, 1], -1) - np.roll(P[:, 0], -1) * P[:, 1]).sum() > 0) else P; n = len(P); e = unit(np.roll(P, -1, 0) - P); no = np.stack([-e[:, 1], e[:, 0]], 1); k = unit(no + np.roll(no, 1, 0)); k = k / np.maximum((k * no).sum(1, keepdims=True), .4); Q = P - k * bevel; t = cut_polygon(Q); V, N, F = [], [], []; k0 = 0
        def fl(v, nn, ff): nonlocal k0; V.append(np.asarray(v, float)); N.append(nn); F.append(np.array(ff) + k0); k0 += len(v)
        fl(np.stack([Q[:, 0], np.full(n, y1), Q[:, 1]], 1), np.tile([0, 1., 0], (n, 1)), t); fl(np.stack([P[:, 0], np.full(n, y0), P[:, 1]], 1), np.tile([0, -1., 0], (n, 1)), t)
        for i in range(n):
            j = (i + 1) % n; o = np.array([no[i][0], 0, no[i][1]]); q = lambda A, a, y: [A[a][0], y, A[a][1]]
            if y1 - bevel - y0 > 1e-4: fl([q(P, i, y0), q(P, j, y0), q(P, j, y1 - bevel), q(P, i, y1 - bevel)], np.tile(o, (4, 1)), [[0, 1, 2], [0, 2, 3]])
            if bevel > 0: fl([q(P, i, y1 - bevel), q(P, j, y1 - bevel), q(Q, j, y1), q(Q, i, y1)], np.tile(unit(o + [0, 1, 0]), (4, 1)), [[0, 1, 2], [0, 2, 3]])
        return s._r(np.concatenate(V), np.concatenate(N), np.concatenate(F), col, at, turn, tint, glow)
    def quad(s, corners, col, grid=0, tint=False, glow=0.):
        """flat four-cornered face (roof side, banner). grid splits it"""
        E = np.array(corners, float); a = max(1, int(np.linalg.norm(E[1] - E[0]) / grid)) if grid else 1; b = max(1, int(np.linalg.norm(E[3] - E[0]) / grid)) if grid else 1; u, w = [x.reshape(-1, 1) for x in np.meshgrid(np.linspace(0, 1, a + 1), np.linspace(0, 1, b + 1), indexing="ij")]; v = E[0] * (1 - u) * (1 - w) + E[1] * u * (1 - w) + E[2] * u * w + E[3] * (1 - u) * w; nn = unit(np.cross(E[1] - E[0], E[3] - E[0])); i = (np.arange(a)[:, None] * (b + 1) + np.arange(b)).ravel(); f = np.stack([i, i + 1, i + b + 2, i + b + 1], 1)
        s.add(v, np.tile(nn, (len(v), 1)), f, col, tint, glow); return s.add(v - nn * .02, np.tile(-nn, (len(v), 1)), f, col, tint, glow)
    def blob(s, f, col, d=None, tint=False, glow=0.):
        """free form from distance functions: m.blob(melt([capsule(..), ellipsoid(..)], .3), "#7a4a36"). d = fineness. col may be a function (points, normals) -> colours"""
        lo, hi = f.lo - .1, f.hi + .1; d = d or max(hi - lo) / 46; lo, hi = lo - 2 * d, hi + 2 * d; g = np.ceil((hi - lo) / d).astype(int) + 1; ax = [lo[i] + d * np.arange(g[i]) for i in range(3)]
        if g.prod() > 6e6: raise SystemExit(f"{s.name}: blob too fine, use d={d * 1.8:.2f}")
        G = np.stack(np.meshgrid(*ax, indexing="ij"), -1); D = f(G.reshape(-1, 3)).reshape(g); S = D < 0; Z = np.zeros(g - 1); W = np.zeros(tuple(g - 1) + (3,)); I = np.stack(np.meshgrid(*[np.arange(k - 1) for k in g], indexing="ij"), -1)
        for a, b in [(np.array(a), np.array(b)) for a in np.ndindex(2, 2, 2) for b in np.ndindex(2, 2, 2) if sum(b) - sum(a) == 1 and all(y >= x for x, y in zip(a, b))]:
            A, B = D[tuple(slice(a[i], g[i] - 1 + a[i]) for i in range(3))], D[tuple(slice(b[i], g[i] - 1 + b[i]) for i in range(3))]; m = (A < 0) != (B < 0); t = np.where(m, A / np.where(m, A - B, 1), 0); W += m[..., None] * (I + a + t[..., None] * (b - a)); Z += m
        ok = Z > 0; idx = -np.ones(g - 1, int); idx[ok] = np.arange(ok.sum()); V = lo + d * W[ok] / Z[ok][:, None]; F = []
        for x in range(3):
            u, w = (x + 1) % 3, (x + 2) % 3; a, b = [slice(None)] * 3, [slice(None)] * 3; a[x], b[x] = slice(0, -1), slice(1, None); q = np.argwhere(S[tuple(a)] != S[tuple(b)]); q = q[(q[:, u] > 0) & (q[:, w] > 0) & (q[:, u] < g[u] - 1) & (q[:, w] < g[w] - 1)]; eu, ew = np.eye(3, dtype=int)[u], np.eye(3, dtype=int)[w]; F.append(np.stack([idx[tuple((q - k).T)] for k in (0 * eu, eu, eu + ew, ew)], 1))
        e = d * .3; N = unit(np.stack([f(V + np.eye(3)[i] * e) - f(V - np.eye(3)[i] * e) for i in range(3)], 1)); return s.add(V, N, np.concatenate(F), col(V, N) if callable(col) else col, tint, glow)
    # ------------------------------------------------------------ nature and buildings: factories, every call with other numbers gives another one
    def leaves(s, blobs, n=2200, size=1.6, colors=("#14463a", "#26703a", "#54a83a", "#96d44a", "#ceec6e"), sun=(-.55, .75, .35), seed=1, core=.8, flowers=0, tint=False):
        """thousands of bent leaves on overlapping balls [(x, y, z, radius, flat .8)], one painted light over the whole crown. This is what makes trees look rich"""
        r = np.random.default_rng(seed); b = np.array(blobs, float); mid = np.average(b[:, :3], 0, b[:, 3]); lo, hi = (b[:, 1] - b[:, 3] * b[:, 4]).min(), (b[:, 1] + b[:, 3] * b[:, 4]).max(); sun = unit(sun); w = r.choice(len(b), n * 2, p=b[:, 3] ** 2 / (b[:, 3] ** 2).sum()); d = unit(r.normal(size=(n * 2, 3)))
        p = b[w, :3] + d * (b[w, 3] * (1 + .15 * noise(d * 3 + w[:, None] * 7, 1.7, seed)) * r.uniform(.86, 1.06, n * 2))[:, None] * np.stack([np.ones(n * 2), b[w, 4], np.ones(n * 2)], 1); q = (p[:, None] - b[None, :, :3]) / b[None, :, 3:4]; q[..., 1] /= b[None, :, 4]; i = np.linalg.norm(q, axis=2); i[np.arange(len(p)), w] = 9; k = np.flatnonzero((i.min(1) > .82) & (p[:, 1] > .15))[:n]; p, d = p[k], d[k]; n = len(p)
        nb = unit(d * [1, 1.25, 1]); no = unit(.7 * nb + .3 * unit(p - mid)); fl = unit(nb + r.normal(scale=.5, size=(n, 3))); sp = unit(np.cross(fl, r.normal(size=(n, 3))) + [0, -.3, 0]); fl = unit(fl - sp * (fl * sp).sum(1, keepdims=True)); se = np.cross(sp, fl); g = size * r.uniform(.7, 1.3, n)[:, None]
        v = np.stack([p - sp * g * .5, p - sp * g * .02 + se * g * .36 + fl * g * .1, p + sp * g * .6 - fl * g * .06, p - sp * g * .02 - se * g * .36 + fl * g * .1], 1).reshape(-1, 3); j = np.arange(n)[:, None] * 4; f = np.concatenate([j + [0, 1, 2], j + [0, 2, 3]]); t = .66 * (.5 + .5 * no @ sun) + .3 * (p[:, 1] - lo) / (hi - lo) + .1 * noise(p, .5, seed + 1) + r.normal(scale=.06, size=n); c = np.repeat(ramp(t, colors), 4, 0); c[0::4] *= .86; c[2::4] *= 1.05
        s.add(v, np.repeat(no, 4, 0), f, c, tint); dk = rgb(colors[0]) * .55 + rgb(colors[1]) * .45; [s.ball((x, y, z), (R * core, R * core * q, R * core), dk, 9, tint=tint) for x, y, z, R, q in b]
        for a in r.permutation(np.flatnonzero(no @ sun > .1))[:flowers]:
            o = p[a] + no[a] * .22; x = unit(np.cross(no[a], [0, 1, .1])); y = np.cross(no[a], x); R = .3 * r.uniform(.8, 1.2); fa = rgb(("#fffffa", "#ff9646", "#ffd6f0")[r.integers(3)]); s.add([o + (x * math.cos(e) + y * math.sin(e)) * R * (1 if m % 2 == 0 else .42) for m, e in enumerate(np.linspace(0, 6.283, 11)[:-1])] + [o], np.tile(no[a], (11, 1)), [[m, (m + 1) % 10, 10] for m in range(10)], np.vstack([np.tile(fa, (10, 1)), rgb("#ffce3c")]), glow=.6)
        return s
    def trunk(s, fork, blobs, r=1.2, colors=("#48282c", "#7a4636", "#a66846"), seed=1, roots=6):
        """trunk with roots that creep over the ground and branches that really reach the crown balls"""
        q = np.random.default_rng(seed); g = np.array(fork, float); m = g * [.4, .55, .4]; fs = [capsule((0, -.5, 0), m, r * 1.05, r * .74), capsule(m, g, r * .74, r * .62)]
        for i in range(roots): a = i / roots * 6.283 + q.uniform(-.3, .3); L = r * q.uniform(2, 3); fs.append(capsule((math.cos(a) * r * .5, r * .7, math.sin(a) * r * .5), (math.cos(a) * L, -.12, math.sin(a) * L), r * .42, r * .13))
        for x, y, z, R, _ in blobs: k = (g + [x, y, z]) / 2 + [x * .12, -R * .22, z * .12]; fs += [capsule(g, k, r * .46, r * .3), capsule(k, (x, y, z), r * .3, r * .14)]
        f = melt(fs, r * .35); return s.blob(f, lambda p, n: ramp(.5 + .3 * n[:, 1] - .24 * n[:, 0] + .16 * np.sin(np.arctan2(p[:, 2], p[:, 0]) * 7 + p[:, 1] * .6) + .1 * noise(p, 1.2, seed), colors), d=max(.3, max(f.hi - f.lo) / 60))
    def grass(s, w=9, n=330, h=1.05, colors=("#58a43a", "#76c042", "#b0e05c"), seed=1, flowers=0, tint=False):
        """tile of w x w studs with blades in tufts. Overlap the tiles (every .8 w, turned)"""
        r = np.random.default_rng(seed); b = r.uniform(-w / 2, w / 2, (max(1, n // 7), 2)); k = r.integers(len(b), size=n); p = b[k] + r.normal(scale=.3, size=(n, 2)); a = r.uniform(0, 6.283, n); H = h * r.uniform(.6, 1.2, n); q = np.stack([np.cos(a), 0 * a, np.sin(a)], 1) * .1; e = np.stack([np.cos(a + 1.2), 0 * a, np.sin(a + 1.2)], 1); o = np.stack([p[:, 0], 0 * H, p[:, 1]], 1); x = (o - np.stack([b[k][:, 0], 0 * H, b[k][:, 1]], 1)) * .8; up = np.array([0, 1, 0]) * H[:, None]; m = o + x * .4 + up * .6; t = o + x * 1.1 + e * H[:, None] * .3 + up
        v = np.stack([o - q, o + q, m + q * .7, m - q * .7, t], 1).reshape(-1, 3); i = np.arange(n)[:, None] * 5; u = r.uniform(-.15, .15, n); c = np.stack([ramp(z + u, colors) for z in (0, 0, .55, .55, 1.)], 1).reshape(-1, 3); s.add(v, np.tile([0, 1., 0], (len(v), 1)), np.concatenate([i + [0, 1, 2], i + [0, 2, 3], i + [3, 2, 4]]), c, tint)
        for j in range(flowers): x, z = r.uniform(-w / 2, w / 2, 2); hh = h * r.uniform(.8, 1.3); s.rod((x, 0, z), (x, hh, z), .03, "#5aa03c", n=4); s.lathe([(0, 0), (.2, .05), (.22, .1), (0, .12)], ("#fffffa", "#ffd850", "#ffa05a")[j % 3], (x, hh, z), 7, glow=.5)
        return s
    def rock(s, at, size, col="#8f8a92", seed=1, cuts=10, tint=False):
        """ball cut by random planes with hard faces. Stack several sizes for a cliff"""
        r = np.random.default_rng(seed); n, m = 26, 16; A, U = np.meshgrid(np.linspace(-1.57, 1.57, m), np.linspace(0, 6.2832, n), indexing="ij"); d = np.stack([np.cos(A) * np.cos(U), np.sin(A), np.cos(A) * np.sin(U)], 2).reshape(-1, 3); q = d @ unit(r.normal(size=(cuts, 3))).T; p = d * np.min(np.where(q > .05, r.uniform(.62, .92, cuts) / np.maximum(q, .05), 9), 1).clip(0, 1)[:, None] * np.array(size, float) / 2; i = (np.arange(m - 1)[:, None] * n + np.arange(n - 1)).ravel(); f = np.concatenate([np.stack([i, i + 1, i + n + 1], 1), np.stack([i, i + n + 1, i + n], 1)])
        v = p[f].reshape(-1, 3); x = unit(np.cross(v[1::3] - v[0::3], v[2::3] - v[0::3]) + 1e-9); x[(x * v.reshape(-1, 3, 3).mean(1)).sum(1) < 0] *= -1; N = unit(np.repeat(x, 3, 0) * .7 + unit(v) * .3); return s.add(v + np.array(at, float), N, np.arange(len(v)).reshape(-1, 3), ramp(.5 + .4 * N[:, 1] + .1 * noise(v, 1.5, seed), shades(col)), tint)
    def ground_sheet(s, x0, x1, z0, z1, height=None, col="#7cc04a", step=3., hole=None, tint=False):
        """ground, hills, dunes, sea bed. height(x, z) -> y (numpy arrays). col = colour, or function (points, normals) -> colours: paint paths, sand, dirt into the ground instead of laying plates on it.
        hole(x, z) -> True where nothing shall be. The same height function goes into Lua for the feet: P.ground"""
        X, Z = np.meshgrid(np.linspace(x0, x1, int((x1 - x0) / step) + 1), np.linspace(z0, z1, int((z1 - z0) / step) + 1), indexing="ij"); x, z = X.ravel(), Z.ravel(); H = (lambda a, b: np.zeros(len(a))) if height is None else lambda a, b: np.broadcast_to(np.asarray(height(a, b), float), a.shape); y = H(x, z); e = .2; n = unit(np.stack([-(H(x + e, z) - H(x - e, z)) / 2 / e, np.ones(len(x)), -(H(x, z + e) - H(x, z - e)) / 2 / e], 1)); v = np.stack([x, y, z], 1); a, b = X.shape; i = (np.arange(a - 1)[:, None] * b + np.arange(b - 1)).ravel(); f = np.stack([i, i + 1, i + b + 1, i + b], 1)
        if hole is not None: q = v[f].mean(1); f = f[~hole(q[:, 0], q[:, 2])]
        return s.add(v, n, f, col(v, n) if callable(col) else col, tint)
    def ribbon(s, pts, w, col, y=.06, thick=0., step=1.5, wobble=0., tint=False):
        """path, river, road or carpet along points [(x, z), ...]. wobble = uneven edge"""
        P = np.array(pts, float)
        for _ in range(3): P = np.array([P[0]] + [q for a, b in zip(P[:-1], P[1:]) for q in (a * .75 + b * .25, a * .25 + b * .75)] + [P[-1]])
        L = np.r_[0, np.cumsum(np.linalg.norm(np.diff(P, axis=0), axis=1))]; t = np.linspace(0, L[-1], max(2, int(L[-1] / step))); C = np.stack([np.interp(t, L, P[:, 0]), np.interp(t, L, P[:, 1])], 1); T = unit(np.gradient(C, axis=0)); q = np.stack([-T[:, 1], T[:, 0]], 1); k = np.array([-1, -.8, -.4, 0, .4, .8, 1]) / 2; r = np.stack([noise(np.stack([t, 0 * t + g], 1), .9, 5) for g in (0, 40)], 1) * wobble; V = []
        for j, u in enumerate(k): V.append(C + q * (w * u + (r[:, 0] if u < 0 else -r[:, 1] if u > 0 else 0))[:, None] if abs(u) > .39 else C + q * w * u)
        v = np.stack(V, 1); n, m = v.shape[:2]; v = np.stack([v[..., 0], np.full((n, m), y) - thick * (np.abs(k) > .45), v[..., 1]], -1).reshape(-1, 3); i = (np.arange(n - 1)[:, None] * m + np.arange(m - 1)).ravel(); c = col(v, None) if callable(col) else rgb(col) * (1 + .05 * noise(v, .8, 3) - .07 * np.tile(np.abs(k) > .39, n))[:, None]; return s.add(v, np.tile([0, 1., 0], (len(v), 1)), np.stack([i, i + 1, i + m + 1, i + m], 1), c, tint)
    def wall(s, w, h, openings=(), col="#e8d8c0", thick=.8, at=(0, 0, 0), turn=(0, 0, 0), grid=1.8, tint=False):
        """wall from x=-w/2..w/2, y=0..h, front at z=0, with REAL openings [(x middle, y bottom, width, height), ...]: depth in the windows is what makes a house believable"""
        xs = sorted({-w / 2, w / 2, *[o[0] - o[2] / 2 for o in openings], *[o[0] + o[2] / 2 for o in openings]}); o0, q0 = s.t, s.R; s.t, s.R = q0 @ np.array(at, float) + o0, q0 @ rot(*turn)
        for a, b in zip(xs[:-1], xs[1:]):
            if b - a < 1e-3: continue
            m = (a + b) / 2; y = 0
            for lo, hi in sorted((o[1], o[1] + o[3]) for o in openings if abs(m - o[0]) < o[2] / 2) + [(h, h)]:
                if lo - y > 1e-3: s.box((m, (lo + y) / 2, -thick / 2), (b - a, lo - y, thick), col, 0, grid=grid, tint=tint)
                y = max(y, hi)
        s.t, s.R = o0, q0; return s
    def window(s, x, y, w, h, frame="#f8f0e2", glass="#5c80b2", lit=False, z=0., sill=True, cross=(1, 1)):
        """window for an opening of wall(): frame, glass set back, bars, sill. lit=True = warm light inside"""
        t = min(.3, w * .1); [s.box((x + q * (w / 2 + t / 2 - .05), y + h / 2, z + .02), (t, h + 2 * t, .5), frame, .06) for q in (-1, 1)]; [s.box((x, yy, z + .02), (w + 2 * t - .1, t, .5), frame, .06) for yy in (y - t / 2 + .05, y + h + t / 2 - .05)]; s.box((x, y + h / 2, z - .45), (w, h, .1), "#ffd88c" if lit else glass, .01, glow=.75 if lit else .1)
        [s.box((x - w / 2 + w * (i + 1) / (cross[0] + 1), y + h / 2, z - .3), (.14, h, .16), frame, .03) for i in range(cross[0])]; [s.box((x, y + h * (i + 1) / (cross[1] + 1), z - .3), (w, .14, .16), frame, .03) for i in range(cross[1])]
        if sill: s.box((x, y - t - .06, z + .3), (w + 1.1, .28, 1.0), frame, .08)
        return s
    def roof(s, w, d, y, h, col="#a8503c", over=1.2, rows=9, tint=False):
        """gable roof over a house w wide (x) and d deep (z from 0 back to -d), tiles in soft rows"""
        for g in (-1, 1):
            for i in range(rows):
                u, v = i / rows, (i + 1) / rows; W = w / 2 + over; yy = y + h * (u + v) / 2 - over * h / (w / 2) * (1 - (u + v) / 2) * .5; x = g * W * (1 - (u + v) / 2); a = math.degrees(math.atan2(h + over * h / w, W)); s.box((x, yy + .1 * (i % 2), -d / 2), (W / rows / math.cos(math.radians(a)) * 1.22, .42, d + 2 * over), rgb(col) * (1 - .07 * (i % 2) + .02 * (i % 3)), .1, turn=(0, 0, -g * a - 4 * g), tint=tint, grid=5)
        s.box((0, y + h + .12, -d / 2), (1.0, .6, d + 2 * over + .1), rgb(col) * .86, .2, 2, tint=tint); return s.plate([(-w / 2, 0), (w / 2, 0), (0, -h * .97)], -.4, 0, "#efe4d2", at=(0, y - .05, -.02), turn=(90, 0, 0))
    # ------------------------------------------------------------ painted shade + file
    def _shade(s, V, N, rays=26):
        """how closed in is every point? Rays through a grid of small cells"""
        T = np.concatenate([v[f] for v, _, _, f, _, _ in s.L]); lo, hi = T.reshape(-1, 3).min(0) - .5, T.reshape(-1, 3).max(0) + .5; c = max((hi - lo).max() / 150, .09); g = np.ceil((hi - lo) / c).astype(int) + 1; O = np.zeros(g, bool); a = np.linalg.norm(np.cross(T[:, 1] - T[:, 0], T[:, 2] - T[:, 0]), axis=1) / 2; r = np.random.default_rng(0); k = np.minimum(np.ceil(a / (c * c) * 2.5) + 1, 60000).astype(int)
        for i in range(0, len(T), 20000):
            q = np.repeat(np.arange(i, min(i + 20000, len(T))), k[i:i + 20000]); u, w = r.random(len(q)), r.random(len(q)); m = u + w > 1; u[m], w[m] = 1 - u[m], 1 - w[m]; p = T[q, 0] + (T[q, 1] - T[q, 0]) * u[:, None] + (T[q, 2] - T[q, 0]) * w[:, None]; O[tuple(((p - lo) / c).astype(int).T)] = True
        j = np.arange(rays) + .5; ph = np.arccos(1 - j / rays); th = math.pi * (1 + 5 ** .5) * j; H = np.stack([np.sin(ph) * np.cos(th), np.cos(ph), np.sin(ph) * np.sin(th)], 1); x = unit(np.cross(N, np.where(np.abs(N[:, 1:2]) < .9, [[0, 1., 0]], [[1., 0, 0]]))); z = np.cross(x, N); out = np.zeros(len(V)); S = max(5, min(14, int(s.ao / c)))
        for d in H:
            D = d[0] * x + d[1] * N + d[2] * z; frei = np.ones(len(V), bool)
            for e in np.linspace(1.9 * c, s.ao, S):
                p = V + N * c * 1.1 + D * e; i = ((p - lo) / c).astype(int); ok = ((i >= 0) & (i < g)).all(1); h = np.zeros(len(V), bool); h[ok] = O[tuple(i[ok].T)]; h |= s.ground and (p[:, 1] < 0); neu = h & frei; out[neu] += (1 - e / s.ao) ** .6 if e < s.ao else 0; frei &= ~h
        return 1 - out / rays
    def parts(s):
        """[(name, points, normals, colours 0..1, faces)], split below the limit of Studio (20000 triangles)"""
        R = []; q = np.array([.42, .38, .62])
        if not s.L: return R
        V, N = np.concatenate([l[0] for l in s.L]), np.concatenate([l[1] for l in s.L]); a = s._shade(V, N) if s.ao else np.ones(len(V)); k = 0
        for t in (False, True):
            L = []; k = 0
            for v, n, c, f, g, tt in s.L:
                if tt == t: L.append((v, n, np.clip(c / 255 * (.93 + .1 * n[:, 1:2]) * (q + (1 - q) * np.clip(a[k:k + len(v)] * 1.12, 0, 1)[:, None]), 0, 1) * (1 - g[:, None]) + np.clip(c / 255, 0, 1) * g[:, None], f))
                k += len(v)
            P, m = [], 0
            for v, n, c, f in L:
                for i in range(0, len(f), 18000):
                    f1 = f[i:i + 18000]; u, w = np.unique(f1, return_inverse=True); x = (v[u], n[u], c[u], w.reshape(-1, 3))
                    if P and m + len(f1) <= 18000: P[-1].append(x); m += len(f1)
                    else: P.append([x]); m = len(f1)
            for i, G in enumerate(P): o = np.cumsum([0] + [len(x[0]) for x in G]); R.append((s.name + (f"_{i}" if i else "") + ("_T" if t else ""), *[np.concatenate([x[j] for x in G]) for j in range(3)], np.concatenate([x[3] + b for x, b in zip(G, o)])))
        return R
def write_mesh(path, v, n, c, f):
    m = (v.min(0) + v.max(0)) / 2; q = np.round(np.concatenate([v - m, n, c], 1), 3); _, i, k = np.unique(q, axis=0, return_index=True, return_inverse=True); f = k.reshape(-1)[f]; v, n, c = (v - m)[i], n[i], c[i]; f = f[(f[:, 0] != f[:, 1]) & (f[:, 1] != f[:, 2]) & (f[:, 0] != f[:, 2])]
    a = np.zeros(len(v), dtype=[("p", "<f4", 3), ("n", "<f4", 3), ("t", "<f4", 2), ("g", "u1", 4), ("c", "u1", 4)]); a["p"], a["n"] = v, n; a["g"] = (0, 0, 0, 127); a["c"][:, :3] = np.clip(c * 255, 0, 255).round(); a["c"][:, 3] = 255
    open(path, "wb").write(b"version 2.00\n" + struct.pack("<HBBII", 12, 40, 12, len(v), len(f)) + a.tobytes() + f.astype("<u4").tobytes()); return np.ptp(v, 0).round(3).tolist(), m.round(3).tolist(), len(f)
def build(files, out):
    """runs the model files, writes .mesh files + index {model: [[file, size, middle], ...]}"""
    import runpy, sys; os.makedirs(out, exist_ok=True); sys.modules.setdefault("shape", sys.modules[__name__]); IX = {}; info = []
    for p in files:
        ALL.clear(); runpy.run_path(p)
        for m in ALL:
            if m.name in IX: raise SystemExit(f"two models are called {m.name}")
            IX[m.name] = []; tri = 0; P = m.parts()
            if not P: raise SystemExit(f"{p}: model {m.name} is empty")
            for n, v, no, c, f in P:
                h = f"{zlib.crc32(np.round(np.concatenate([v.ravel(), no.ravel(), c.ravel()]), 3).tobytes()):08x}"; z = f"own_{n[:-2] if n.endswith('_T') else n}_{h}" + ("_T" if n.endswith("_T") else ""); g, mid, k = write_mesh(os.path.join(out, z + ".mesh"), v, no, c, f); IX[m.name].append([z, g, mid]); tri += k
            V = np.concatenate([x[1] for x in P]); g = np.ptp(V, 0); info.append(f"{m.name}  {g[0]:.1f} wide x {g[1]:.1f} high x {g[2]:.1f} deep, {tri} triangles" + ("   ! foot is at y=%.1f" % V[:, 1].min() if abs(V[:, 1].min()) > .7 and m.ao else ""))
    return IX, info
