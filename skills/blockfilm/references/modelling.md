# Building own models (no Blender, no upload)

Files in `models/*.py` of the video folder, then `BF model` -> `models.jpg` with a picture of all of them; in scene.lua `BF.put("Name", ...)`.
They are real rounded meshes with painted light and shade in the corners. Building again takes seconds: look, change, look.
```python
from shape import *
m = Model("Lamp")                                              # front = +z, foot at y=0, 1 stud = 1, a person is 5.2 high
m.lathe([(1.1,0),(1.0,.3),(.25,.5)], "#4a4e60")                # turned: (radius, height) from bottom to top
m.tube([(0,.4,0),(0,5,0),(.4,6,0),(1.2,6.2,0)], .12, "#4a4e60", smooth=2)
m.lathe([(.9,0),(.5,1.1),(0,1.1)], "#ffffff", at=(1.2,5.1,0), tint=True)   # tint=True: BF.put("Lamp",cf,{tint=C(..)}) colours it
m.ball((1.2,5.2,0), .3, "#ffe6a0", glow=.9)                    # glow = no shade on it
```
| shape | for |
|---|---|
| `box(at,size,col,r=.12,seg=1,turn=(x,y,z),grid=0)` | boards, furniture; `r=.35*thinnest side, seg=3` = cushion; `grid=3` on big faces so that shade can fall on them |
| `lathe(profile,col,at,n=24,arc=360,cols=[..])` | lamps, bottles, wheels, towers, domes, bells; `cols` = one colour per piece of the profile |
| `rod(a,b,r,col,r2=)` · `tube(points,r,col,smooth=2,closed=False,radii=[..])` | legs, posts · cables, handles, branches, tentacles, neon, railings |
| `ball(at,size,col)` | eyes, fruit, knobs; size may be (rx,ry,rz) |
| `plate([(x,z)..],y0,y1,col,bevel=.05,turn=(90,0,0))` | any outline: star, sign, arrow, letter, gable, leaf. The outline is **x, z (seen from above)**, y0..y1 is the thickness: `turn=(0,0,0)` = lies flat (roof, puddle), `turn=(90,0,0)` = stands up facing the front (sign) |
| `quad(4 corners,col,grid=)` | cloth, banner, roof side |
| `blob(melt([capsule(a,b,r,r2),ellipsoid(c,g),roundbox(c,g,r)],k),col)` | animals, monsters, bodies, stones, clay. `carve(a,b)` cuts out (mouth). Sizes: `ellipsoid` takes the radii (half), `roundbox` the full size. `col` may be a function(points,normals) |
| `leaves([(x,y,z,radius,flat)..],n=2200,size=1.6,colors=(dark..light),flowers=)` + `trunk(fork,balls,r)` | trees and bushes with a painted crown. Other balls = another tree. Autumn, cherry, palm-like: other colours and balls |
| `grass(w,n,h)` · `rock(at,size,col,seed,cuts)` | tufts for `BF.scatter` · stones, cliffs |
| `ground_sheet(x0,x1,z0,z1,height,col,step=3,hole=)` | landscape; `height(x,z)` with numpy, `col(points,normals)` paints path, sand, snow. `Model(name, ao=0)` |
| `ribbon([(x,z)..],width,col,wobble=)` | roads, rivers, carpets on flat ground |
| `wall(w,h,[(x,y,w,h)..],col)` · `window(x,y,w,h,lit=)` · `roof(w,d,y,h,col)` | houses with real openings |
`m.move(pos,turn)` places everything that follows. `ramp(0..1,[colours])`, `shades(colour)`, `noise(points,freq)` for colours. `Model(name, ao=2.2, ground=True)`: ao = reach of the corner shade (house 3-4, prop 2, ground 0); `ground=False` for things that do not stand on the floor (head, arm).

## What makes a model look expensive
1. **Silhouette first.** Black it out: recognisable? Exaggerate: roof bigger, legs thinner, belly fatter. Slightly crooked beats exact.
2. **Three sizes of detail:** 1 big form, 3-6 middle parts, a few small ones in ONE place (door, handle, face). Even detail everywhere is noise.
3. **Thickness and depth:** frames stick out, glass lies back, lids overlap. No paper-thin plates.
4. **Round every edge** (r .05-.2). The light line on the edge is what looks modelled.
5. **3-4 colours,** the darkest at the bottom, one accent. Neighbouring boards differ by 3-6 %.
6. **Nothing floats or stops in the air:** every part touches or goes into another one.
7. Things that shall move are own models with their zero point in the joint: door at the hinge, arm at the shoulder, wheel in the middle. Put them together with `BF.puppet` (`flex.md`).
Budget: prop 500-3000 triangles, tree 5000-9000, house 5000-12000, ground 25000. The command prints them.
Traps: `lathe` wants bottom to top. Two flat faces in the same place flicker: 0.03 apart. Heads of creatures: eyes big, set into the form, with a light spot. Look at every new model from the front AND in the scene next to a person.
