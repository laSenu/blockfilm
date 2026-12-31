# Own models for this film. Look at them with: bf.py model     All shapes: references/modelling.md
from shape import *

# a narrow old house, a little crooked, with real windows and a stoop
for i, (wall, roof, lit) in enumerate((("#8a93b8", "#4a4668", True), ("#b58f8a", "#54405c", False), ("#7fa0a4", "#3f4a66", True))):
    m = Model(f"House{i}", ao=3.5); w, h, d = (13, 11, 12)[i], (15, 18, 13)[i], 12
    o = [(x, y, 2.4, 3.4) for y in np.arange(8, h - 3.5, 5) for x in (-w / 4, w / 4)] + [(-w / 4, .8, 3, 6.4), (w / 4, 2.8, 2.6, 3.2)]
    m.wall(w, h, o, wall).box((0, h / 2, -d), (w, h, .8), wall, 0, grid=4); [m.box((s * (w / 2 - .4), h / 2, -d / 2), (.8, h, d - .8), wall, 0, grid=4) for s in (-1, 1)]
    for k, q in enumerate(o):
        if q[1] > 1: m.window(*q, lit=lit and k % 2 == 0, frame="#e8e2ee")
    m.box((-w / 4, 4, -.45), (2.9, 6.3, .3), "#5a3a3c", .05); m.ball((-w / 4 + 1, 3.8, -.2), .15, "#e8c060"); m.box((-w / 4, .4, 1), (4.2, .8, 2.4), "#8d8aa0", .12)
    m.box((0, 7.1, .1), (w + .3, .5, .7), "#d8d2e0", .1); m.roof(w, d, h, 5.5, roof)
m = Model("Street", ao=0)
def paint(v, n): s = (np.abs(v[:, 2] - 14) < 8)[:, None]; return (rgb("#4a4c66") * s + rgb("#8f8ca6") * (1 - s)) * (1 + .06 * noise(v, .5, 2) + .04 * noise(v, 2.2, 3))[:, None]
m.ground_sheet(-110, 110, -30, 70, None, paint, step=1.6)
