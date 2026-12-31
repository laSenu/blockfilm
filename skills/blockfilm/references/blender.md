# Filming in Blender

Same way of working, same commands, same shot language as in Roblox Studio. Only the scene file is `scene.py` (Python) instead of `scene.lua`. `BF new NAME --blender` makes a working example.
**You decide with the user where to film, and switch without fuss:**

| | Roblox Studio | Blender |
|---|---|---|
| right for | real Roblox avatars, catalog hair and clothes, "it must look like the game" | soft light, blurry backgrounds, full control, going on by hand afterwards, an own `.blend` as the world |
| needs | Studio open, account, MCP switch | only Blender 4.2 or newer, runs invisible in the background |
| gives | mp4 | mp4 **and** a normal `.blend` with cameras, cuts and keys (`BF blend`) |

The user says "in Blender", "my .blend", "keyframes", "I want to edit it myself": Blender. "My avatar", "real Roblox look": Studio. They say nothing: take what `BF setup` found; if both are there, Studio for Roblox stories.
Do not use a Blender MCP for this and do not click in Blender: `BF` starts it by itself, without a window. The user may keep their own Blender open.

**First camera, cuts and movement, then props.** People stay for what happens and how it is shown, not for the tenth chair. Order of work:
1. grey boxes and people at their spots, 2. shot list with camera and cuts, `BF sheet`, `BF strip`, 3. acting and movement, 4. the showpiece, 5. only then details, light and small things.

## The file
```python
def shop(P):                                   # a place: build it, return the spots
    room(P, 20, 14, wall="#d8c8b0", window=[-5])
    put("Counter", (3, 0, -2), 90, tint="#c05040"); lamp((0, 8, 0), "#ffd6a0", 2.4)
    ball = part(1.2, (0, 0, 0), "#ff5a4a", "ball")
    P.live = lambda t: place(ball, (4, .6 + drop("L2:falls", t, 9), 1), (t * 90, 0, 0))      # everything that moves: a function of time
    return dict(door=(5, -4, 180), counter=(3, 1, 0))
film = dict(format="9:16", music=[(0, "groove")], tail=1.2,
    cast=dict(max=dict(type="boy", shirt="hoodie_yellow", pants="jeans", hair="messy", haircolor="brown", skin="warm")),
    places=dict(shop=(shop, "inside", "room")),        # function, light, ambience
    shots=[dict(at=0, who=dict(max=dict(pos="door", to="counter", face="happy")), cam=dict(size="full", on="max", angle=30)),
           dict(at="L2:falls", cam=dict(size="close", on="max", angle=-15), sounds=[("L2:falls+0.55", "thud", 1)])])
```
x = right, **y = up**, z = towards the viewer, a person is 5.2 high (the same as in Studio, not Blender's own axes). Times, acts, faces, `who`, `cam`, `props`, `sounds`, `trans`, `music`, `captions` work as in `scene.md`, written as Python. Differences:
- pos: `(x, z)`, `(x, z, face)`, `(x, z, face, y)`, a spot, `dict(near="door", dx=1, dz=2, face=20)` or `lambda t: (x, z, face, y)` for riding on something. Same place with another face = turns round on the spot. Free camera: **`frm=`** (not from) with `to=`, `look=`, `look2=`.
- hold: `"Mug"` or `dict(model="Phone", text="12:01", image="chat.png", s=1, y=-.2, turn=(0,90,0))`, `hold=""` = away. props: `dict(model="CardboardBox", pos=(0,2), at="L2:box", drop=12, to=, till=, s=, turn=)`.
- hair: messy short bob long ponytail twin soft (modelled by the package, no catalog). shirt/pants: the same names, a picture made with `BF outfit NAME ...`, or a plain colour `"#c03030"`. `wear=[dict(model="MyHat", at=(0,.62,0))]` = own model. Wardrobe, catalog clothes, slim bodies and the cartoon wear list exist only in Studio.
- **`touch="handle"`** in who: the right hand goes to a spot, a point `(x,y,z)`, `"obj:Name"` or `lambda t: (x,y,z)`; `touch=("L", point)` = left hand. For doors, buttons, pointing at a thing. He must stand about 2 away and face it.
- shot `insert=dict(model="Phone", text="HI")` (or image=, any model, `fill=.7`): the thing fills the picture. cam `keep=["max", (0,9,-4)]` = must stay in the picture, `sheet` warns. cam `ok=True` = blocked view is wanted, no warning.
- A misspelled option is reported as "unknown option". Not in Blender: cast `body=`, hold `cf=`, avatar.
- actions: idle talk walk run sneak point wave hold phone think armscrossed handsonhips cheer jump shock facepalm shrug sad sit sitfloor sleep work reach dance laugh raisehand fall. Own: `ACT["salute"] = lambda t, k: (base(t, k) | dict(rs=[150, 0, 20]), {})`. Joints: rs ls shoulders, re le elbows, rh lh hips, rk lk knees, neck waist root = [forward/up, twist, out to the right] in degrees; second value `dict(up=1)` lifts off the ground.

## Tools
- **Build:** `part(size, pos, color, shape, turn, glow=, clear=, r=)` with box ball cyl cone wedge (pos = middle, edges are rounded by themselves) · `put(name, foot, turn, s, tint=)` = shelf and your `models/*.py` (`BF gallery`, `BF model`) · `board(w, h, pos, text, img)` · `room(P, w, d, h, window=[x])` · `scatter(names, n, (x0,x1,z0,z1), gap, free=[(x,z,r)])` · `lamp(pos, color, power, size=, spot=60, turn=)`. More for part: `metal= rough= shadow=False name=` (names appear in warnings).
- `room()` is open towards the camera and has no hole for a door. For a reverse shot (camera at the back wall) or a real doorway build the walls from `part`.
- Tiny or giant: cast `scale=.05` ... `6` works. A small world is the same place built with every measure times s, lamps times s*s. The lens cuts off everything nearer than 0.1.
- **Door on its hinge:** `place(door, mov(-1.5, 0, -7) @ Ry(-100 * ease("L2:opens", "L2:opens+0.5", t)) @ mov(1.5, 3.4, 0))` (hinge point, turn, middle of the door seen from the hinge). Matrix tools: `mov Rx Ry Rz ang scl`, also `T sin cos pi clamp mix Vector`.
- Hills: `P.ground = lambda x, z: height`, people stand and walk on it. Own bmesh or bpy code is welcome too, everything of Blender is there (`bpy`, `np`, `Vector`).
- **Move:** `place(object, (x,y,z), turn, s)`, s may be `(x,y,z)`. Curves 0..1: `ease(a,b,t)` soft · `whip(a,b,t)` slow, very fast, soft · `spring(a,t)` pops with overshoot · `drop(a,t,height)` falls and bounces · `wob(t,speed)` endless drifting. a, b are times like `"L3:door+0.1"`.
- **Effects** in `fx=lambda t, X: ...`: `burst(X,t,"L4:boom",(x,y,z),color=,glow=6)` · `confetti` · `puff` · `ring` · `rain(X,t)` · `snow(X,t)` · `shake([("L4:boom",1.5)])`. Several: `(burst(...), puff(...))`.
- **Stick something to a person:** `M = PEOPLE["max"].B["H"]` in live or fx (H head, T chest, RA LA arms, RL LL legs) = matrix, `PEOPLE["max"].hand("R").translation` = right hand; `place(ob, M @ mov(0, 1, 0))`.
- **Light:** day morning golden night inside inside_night, or `dict(sun=(color, strength, height, direction), sky=(above, horizon, ground, strength), key=.6, cube="day"|"sunset"|"night"|None)`. key = soft light on the faces.

## Camera and cuts
`cam=dict(size=, on=, angle=, height=, move=, amount=, zoom=, roll=, fov=, dof=, shaky=, steady=)`. size: extreme close medium full wide epic. move: push pull orbit rise slide tilt static follow. `fly=[dict(pos=,look=,fov=,roll=,at=,stop=), ...]` = one smooth line through all points, or `fly=lambda t, S: (pos, look, fov, roll)`.
The camera keeps faces free by itself and says so. `on="obj:Name"` or an object looks at a thing.
- **A cut needs a reason:** a new thought, a reaction, a better look at what matters. Cut on the stressed word or in the middle of the action, never in the pause after it.
- Every cut changes size and angle clearly (30 degrees or more). Wide shows where, close shows what somebody feels.
- **Never the same move twice in a row.** Still, then flying, then following. A still picture between two moves makes both stronger.
- Start the move on a word, let it arrive on a word. A move that never arrives feels like a screensaver.
- Short: 1-2.5 s per picture, one fast series (3-4 pictures of 0.3-0.6 s), then one picture that breathes.
- Something close in front, the person in the middle, something far behind: depth is the cheapest beauty there is.
- First frame: something is already happening. Biggest picture right after the music stops.

## Movement that looks alive
- Nothing moves evenly. Heavy: starts slow, stops hard, the ground answers (`puff`, `shake`, thud). Light: overshoots and swings (`spring`).
- One thing leads, the rest follows 2-4 frames later: eyes, head, body, arm. Groups never in step: `"L2:go" + f"+{i*.06}"`.
- People do something while they talk (`work`, `hold`, `to`), and react 0.1-0.2 s before the line that causes it ends.
- Curves instead of straight lines, a little turn in everything that flies.

## An own .blend as the world
```python
base = "my_room.blend"            # must stand alone on its line; it is opened, never saved over
def world(P): return dict(desk=(2, -1, 180))
film = dict(places=dict(room=(world, "own", "room")), ...)      # "own" = keep the user's light and sky
```
Its animations run along (frame 1 = second 0). Find things: `bpy.data.objects["Lamp"]`, look at them: `on="obj:Lamp"`. Blender (x, y, z) = here (x, z, -y): `vec(None, bpy.data.objects["Desk"], 0)` gives the place of an object in stage measures.
People too big or small: give the cast `scale=`. Look round first with `BF world`.

## Handing it over
`BF blend` writes `NAME.blend`: every shot has its own camera, every cut is a marker in the timeline, people, things, light and lens have normal keys, the voice lies in the sequencer.
Move a marker = move the cut. Tell the user: "Open it, press numpad 0, press space." Changes made there by hand do not come back into `scene.py`: from then on they render in Blender.
Sound mix, captions and transitions belong to the mp4 of `BF finish`.

More for Blender (dolly zoom, crane, chase, slow motion, focus pulls, flying parts, light trails) is in BlockFilm Premium. Everything here is enough for a finished film.

## When something looks wrong
| what | do |
|---|---|
| picture too dark or burned out | `key=` in the shot, power of lamps, `exposure=.3` in film. Glowing things: glow 2-5 |
| camera "moved by itself" in rooms | leave the side towards the camera open (`room()` does it) or make `front=` bigger |
| thing flickers | two surfaces in one place: move one by 0.03 |
| person faces the wrong way | face 0 = towards the viewer, 90 = to the right, 180 = away |
| no graphics card, very slow | `samples=12` in film (24 is normal, 48 for very soft light), `BF render --draft` first |
| error with a line number | the line of your `scene.py` |
