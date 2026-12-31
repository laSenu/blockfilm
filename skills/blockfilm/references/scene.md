# scene.lua: every option

The file returns one table: `{format=, music=, cast=, places=, shots=, sounds=, captions=, fx=}`. The template from `BF new` is a working example.
`BF`, `V` (Vector3.new), `CF` (CFrame.new), `C` (Color3.fromRGB), `A(x,y,z)` (angles in degrees) are ready to use. The world is in studs: a person is 5.2 high.

## Time
Seconds, or tied to the voice: `"L3"` line 3 starts · `"L3.end"` · `"L3:door"` the word door in line 3 · `"L3:the#2"` the second "the" · `"end"`. All with `+0.2` / `-0.2`.
Tie everything to words. If the voice changes, the film still fits.

## cast
```lua
max = { type="boy",  shirt="hoodie_yellow", pants="jeans", hair="messy", haircolor="brown", skin="warm" }
zoe = { type="girl", shirt="sweater_blue", pants="jeans_dark", hair="long", haircolor="black", skin="light" }
tim = { type="kid",  shirt="stripes_blue", pants="shorts_sand", hair="messy", haircolor="red" }
```
- type: `boy` · `girl` · `kid` (boy at 82 %; `face="girl"` for a little girl). All are classic **block bodies (R6)**, the girl with a slimmer waist. This is the standard: use it unless the user asked for another body.
- own things on the head or body: `wear={ {model="Beard",at={0,-.35,.6}}, {model="Nest",at={0,.75,0},s=1.1} }` = your own model (models/*.py), at = x, y, z (front) from the middle of the head (block head: 1.25 wide). It moves with the head.
- a sign whose text changes: `local b=BF.board(4,1,cf,{text="2 MIN"}) local x=b:FindFirstChild("Text",true)`, then in `P.live`: `x.Text = t>3 and "40 YEARS" or "2 MIN"`.
- face style: the standard is **big white eyes with a thick black line, oval pupil, thick brows, outlined mouth** (girls with lashes). In the cast: `face="girl"|"boy"` picks lashes or not, `face="small"` = small quiet eyes, only when the user or the art style wants it.
  `scale=1.1`, `body=V(1.2,1,1.3)` = broader block person. Only if the user wants it: `type="girl", body="slim"` = modern slim body (R15) with `top="sweater"|"tshirt"|"jacket"|"coat"`, `color="#3f7fd0"`, `pants="#2e3042"` (colours instead of shirt pictures).
- shirt: tee_red stripes_blue hoodie_yellow hoodie_mint overall_green jacket_teal suit_dark sweater_pink sweater_blue plain_white. pants: jeans jeans_dark joggers_dark shorts_sand skirt_dark.
  Other colours: `BF outfit red_hoodie hoodie #c03030 #ffffff`, then `shirt="rbxasset://blockfilm/art/red_hoodie.png"`. Styles: tee plain stripes sweater hoodie jacket overall suit | jeans joggers shorts skirt.
- hair: messy bob long ponytail twin soft, or any catalog hair id as a number, `false` = none. haircolor: brown black blond red white teal pink purple or "#rrggbb".
- skin: light warm tan brown dark or "#rrggbb".
- wear: `{"tophat","glasses","moustache"}`, with colour `{ {"cap",color="#c03030"} }`. There is: tophat cap crown chefhat bow headphones glasses sunglasses moustache beard · random and funny: cone propeller bucket pan plunger duckie horns halo goggles headband antenna flower umbrella monocle eyepatch snorkel (duckie = rubber duck, pan = frying pan with an egg). Only when the user wants it funny; the standard cast wears none of them.
  Hats sit best on `hair=false`, bob, long or soft; on spiky `messy` hair they are made wider by themselves.
**Look at `references/cast.jpg` before you choose**: every action, hair and face, each on a girl and a boy. bob, long, ponytail, twin and soft read as girls' hair; for a boy take messy, a catalog id, or `false` with a hat.
Give everyone one clear colour. The hero gets the warmest or brightest one.

## places
`home = { function(P,o) ... build ... return {sofa=BF.at(-5,-5,0)} end, light="inside", sound="room" }`. There are no ready places: `worlds.md` shows how to build one, `modelling.md` how to make own models.
light: `day morning golden night inside inside_night` or an own table (`light.md`). A shot may choose another one with `light=`: that counts for this one shot only, the next shot is back to the light of its place. A whole scene at sunset: write it on every shot of the scene.

## shots (in order, each one lasts until the next one starts)
```lua
{ at="L2", place="home",
  who = {
    max = { {pos="sofa", act="phone", hold="Phone"}, {at="L2:what", act="shock", face="wow", hold=""} },   -- first state, then changes
    zoe = { pos={6,1,face=-40}, to={1.5,1,face=-60}, act="walk", look="max" } },
  cam = { size="medium", on="max", angle=25, move="push" },
  trans = "whip", sounds = { {"L2:what","boom",1} }, props = { {"CardboardBox", pos={0,2}, at="L2:box", drop=12} } }
```
`who` left out = the same people simply go on (use this for a cut to another angle in the same moment). Write `who` again when something new starts.
A person's changes keep everything that is not mentioned (pos, face, hold ...).

**who options**
- pos / to: a spot name of the place, or `{x, z, face=degrees}` (face 0 = towards the front of the set (+z), 90 = to the right, 180 = away), or `{dx, dz, near="sofa", face=20}`.
- `to` makes them go there: walking by default, `act="run"`, `act="sneak"`, `speed=9`, or `by="L4"` = arrive exactly then. Carrying works: `act="hold"` with `to`.
- act: idle talk walk run sneak point wave hold phone think armscrossed handsonhips cheer jump shock facepalm shrug sad sit sitfloor sleep work reach dance laugh sneeze raisehand fall.
  idle turns into talking by itself while the person speaks. Give an act only if the hands do something special.
  sit: `seat=2.0` (height in studs: chair 1.9, sofa 2.0, log 1.5, bench 2.3), stand point = the seat itself. sleep: `seat=3.2` on the bed, `pos={-8.6,-1.5,face=180}`.
  raisehand works while sitting too (give `seat`). fall = forwards, `back=true` on the back, lands after 0.55 s (add sound thud and BF.puff there).
  work = busy hands over a table (`rate=1.4` speed).
- face: `calm happy laugh smirk brow side bored angry rage sad cry worried scared wow shock confused wink disgust proud`. Mouth and blinking move by themselves, and the feeling stays while they talk (a sad person talks sadly). `blink=false` = never blinks (a staring contest).
  Start neutral, change it when something happens in the story: 2-4 faces per person in a short are plenty. A mix of good and bad moods, not one worried face for the whole film.
- look: `"zoe"`, `"camera"`, `"ahead"`, or `{x,y,z}`. Without it everybody looks at whoever speaks. `turn="zoe"` turns the whole body.
- hold: any model name (`"Mug"`, `{"Book", s=.8, tint=C(200,60,60)}`), `{"Phone", text="1 NEW MESSAGE"}` or `{"Phone", image="chat.png"}` (own picture in `art/`, about 550x1060), `{"Note", text="DO NOT OPEN", w=1.6, h=1.2}`. In both hands with act="hold" (the arms open as wide as the thing is), otherwise in the right hand. A Note shows its text to the front. `hold=""` = put it away.
- Up and down: `to={x,z,y=-2}` with the same x and z glides (a lift, sinking into a box, rising like a ghost), `speed=4` studs per second.
- joints: fine tuning in degrees, e.g. `joints={rs={120,0,10}}` (rs ls shoulders, re le elbows, rh lh hips, rk lk knees, neck, waist, root; x+ = forwards/up).

- The height of the ground is found by itself. **Riding:** `pos=function(t) return CFrame end` sticks a person to something that moves (creature, car, lift, wave). A plain `CF(x,y,z)` shows their **back** to the camera, `CF(x,y,z)*A(0,180,0)` their face; `shadow=false` takes away the ground shadow. See `flex.md`.
- arms: `act="sit", arms="phone"` = legs of one action, arms and head of another (sit + phone, sit + point, walk + wave ...).
- somebody changes (gets old, puts on a costume): two entries in `cast`, the first one is in the shots before, the second in the shots after. In the middle of a shot: hide one with `pos=function(t) return CF(0,t<3 and 0 or -80,0) end`, best behind a puff or a whip of the camera.
- height: `pos={x,z,y=5.2,face=0}` puts a person higher: on a table, or one on the shoulders of another (block person: +4).

**cam options**
- size: extreme close medium full wide epic. on: a name, several `{"max","zoe"}`, or a point `{x,y,z}`. zoom=1.2 a bit closer.
- angle: degrees around the person, 0 = from the front, + = from their left side. 15-35 is flattering, 60-90 profile, 150-180 from behind.
- height: studs above eye level (+3 from above, -2 from below = powerful).
- move: push (default, slow) pull orbit rise slide tilt static. amount=2 stronger. Whoever walks is followed by itself (`move="static"` stops that).
- free (checked for a blocked face only if look or on is a person, and for things right in front of the lens; the soft light on faces fades out when the camera is more than 13 studs away): `from={x,y,z}, to={x,y,z}, look={x,y,z} or "max", look2=, fov=40`. For openings and reveals.
- flight: `fly={ {at=,pos={x,y,z},look={x,y,z}|"max",fov=,roll=}, ... }` = smooth curve through any number of points (`stop=true` = halts there), or `fly=function(t,S) return pos, look, fov, roll end`. Add `on="max"` if his face must be checked (leave it out for an extreme close-up of eyes: the check then reports the face itself). In the function read positions from the person's own `pos` function, not from `BF.act.max`: the camera is set before the people are posed. See `flex.md`.
- `roll=6` tilts any shot.
- `keep={"max","door",{0,9,-4}}` = people, spots or points that must stay in the picture: `sheet` and `strip` warn when one leaves it. Use it on every free camera.
- If something blocks the face, the camera looks for a free place by itself and the report tells you. `lock=true` forbids that. `over="max"` allows max in the foreground (over-the-shoulder shot). steady=true = no handheld movement. dof=.4 = blurry background, dof=false = none.

- **Thing big in the picture** (phone screen, letter, ticket): `insert={"Phone", image="chat.png", by="max"}` in the shot. It is held right into the camera, `by` = whose hand, the world behind goes soft. Options `fill=.74` (share of the picture), `turn`, `tilt`. Any hold thing or model works. Do not aim a normal camera at a hand.
- **Own things to hold:** `function BF.PROPS.Pizza(o) local m=Instance.new("Model") BF.part(V(1.7,.3,1.7),CF(),C(206,176,140),{parent=m}) m.WorldPivot=CF() return m end` above the `return`, then `hold="Pizza"`.

**props**: `{model, pos=, at=, till=, s=, tint=, drop=height, to=pos, len=seconds, cf=A(0,30,0)}`. `from="max"` = falls out of his hand at `at` (set his `hold=""` at the same time). With `at` they pop up springy; with `drop` they fall and bounce.
**trans** (into this shot): whip (jump to another place or time) · zoom (rushes in, for impacts) · fade · flash. Without: a hard cut, right for most.
**sounds** `{time, name, loudness}`: pop whoosh swish ding boom click knock door thud splash coin sparkle riser tick paper bell buzz crash boing scare heart step · big ones: rumble roar drop stomp flyby gust snap inhale. Own files: put them in `sfx/` and write the file name. Footsteps and ambience come by themselves.

## music
`music = { {0,"tropic"}, {"L5.end-0.1","none"}, {"L6","mystery"} }`: tropic (summery, curious) · mystery (sneaky) · calm (warm) · epic (driving, big) · groove (dry, cool) · none. It ducks under the voice by itself.

## captions
One word at a time by default. `captions={color="#ffe14d", y=.71, size=84, upper=true}` or `{off=true}`. `caption_y=.82` inside a shot moves them when something important is there.

## Film extras
`tail=1.6` seconds after the last word (default 0.7): give the last picture time. `offscreen={"ben"}`: ben may speak without being in the picture.

## Effects: `fx=function(BF,t,X,S) ... end` in a shot (or for the whole film)
Called for every frame with the film time t. It must depend on t only (no waiting, no randomness without a fixed seed).
```lua
fx = function(BF,t,X)
  BF.confetti(X,t,"L6:won",V(0,3,0))                       -- burst at a time and a point
  BF.burst(X,t,"L6:boom",V(2,1,0),{n=40,color=C(255,180,60),power=12,glow=true})
  BF.puff(X,t,"L6:boom",V(2,.3,0),{color=C(230,220,200)})    -- soft dust or smoke, for landings and doors
  BF.rain(X,t)  -- also BF.snow(X,t), BF.fireflies(X,t,V(0,1,0))
end
```
More for big moments (ring, debris, trail, speedlines, assemble, slow motion): `flex.md`.
Camera shake: `fx=function(BF) BF.shake{{"L4:boom",1.5}} end` for the whole film.
Own things: `X.my = X.my or BF.part(V(1,1,1),CF(0,5,0),C(255,0,0),{mat=BF.MAT.Neon})` and then move it: `X.my.CFrame = CF(0, 5+math.sin(t*3), 0)`.
A person's model is `BF.act.max.m` (parts: Head, and for boys Torso, Left Arm, Right Arm ...), hand: `BF.hand(BF.act.max,"Right")`. A hand to any point of the body, for own actions: `BF.ACT.salute=function(t,k) local p=BF.ACT.idle(t,k) BF.grab(p,1,{.5,.5,.1},{1,-.5,0},true) return p end` above the `return` (1 right / -1 left hand, target {x,y} in half widths and heights + distance in front, elbow direction, true = measured on the head, left out = on the chest). Attach things in fx: `X.my.CFrame = BF.act.max.m.Head.CFrame*CF(0,1,0)`. Materials: BF.MAT = Enum.Material; SmoothPlastic keeps colours true, Fabric and Wood darken them.
Parts: `BF.part(V(width,height,depth), CF(x,y,z)*A(0,30,0), C(r,g,b), {shape="ball"|"cyl"|"wedge", mat=BF.MAT.Neon, clear=0..1, shadow=false, parent=X.f})`; it returns the Roblox Part.
**Somebody inside or behind something** (box, bed, counter): stand the person at the spot, build the thing around them out of 4 walls in the place function, and hide the legs behind the front wall. Moving lid: create it once in fx (`X.lid = X.lid or BF.part(...)`), then set `X.lid.CFrame` from t with `BF.ease`. Ready boxes (`CardboardBox`, `CrateBlue`) are closed.
Helpers: `BF.ease(a,b,t)` smooth 0..1 · `BF.spring(a,t)` pops with a little overshoot · `BF.time("L3:door")` · `BF.put(model,cf,{s=,tint=})` · `BF.board(w,h,cf,{text=,back=,color=,glow=,image="mypic.png"})` (front = -Z of cf; own pictures: folder `art/` in the video folder; write the name out in full, a name put together with `..` is not found and stays empty) · `BF.lamp(pos,color,brightness,range)`.
