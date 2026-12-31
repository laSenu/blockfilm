# Showpieces: the moment nobody expects

**Filming in Blender?** Read this for the ideas and the order of work. The functions written as `BF.x` / Lua and the light table are for Studio; what there is in Blender stands in `blender.md`.

**Every video gets at least one, also when the user asked for something simple.** It is the moment where a viewer thinks "wait, how did
they do that?" and watches again: a tiny hero riding something gigantic, a house that stands up, a flight through a keyhole into another
world, a city folding shut. The user never has to ask for it. It is what you add as a director.

## Find it (before scene.lua)
1. Take the **central thing or sentence of THIS story**. The showpiece grows out of it; it never comes from outside. A pizza story does not need a dragon; it needs a pizza the size of a stadium.
2. Push it with one of these levers, write down **five** versions, throw away the first two (everybody has those):
   | lever | question |
   |---|---|
   | scale | what if it is 50 times bigger, or the hero is 50 times smaller? |
   | number | what if there are ten thousand of them, and they move? |
   | alive | what if the building, vehicle or tool stands up and has a will? |
   | ride | what is the last thing one should be able to ride, surf, climb or steer? |
   | one take | which three places could one single flight connect without a cut? |
   | transformation | what turns into what, in front of our eyes, piece by piece? |
   | gravity | what happens if down is suddenly somewhere else, or time nearly stops? |
   | world edge | what if this world is on a tray, in a snow globe, on somebody's desk? |
3. Take the one that (a) you understand without sound in one second, (b) has a tiny human in it for scale, (c) makes the story **better** (turning point, punchline or hook), (d) the hero treats dryly.
4. Say it to the user in one sentence with the story. They may veto it. Do not ask whether they want one.
A showpiece changes the picture, never the user's words or plot.

## Stage it: the five beats
| beat | length | what |
|---|---|---|
| calm before | 0.6-1.2 s | normal picture, music thin or gone, a small sign: dust falls, a cup trembles, a shadow |
| release | 0.2-0.4 s | cover opens / it breaks free / the drop. Sound: `inhale` or `riser` before, silence for 2-4 frames, then `stomp`, `drop`, `boom` |
| biggest picture | 1.5-3 s | the whole thing, tiny person inside, the camera **moves through depth** (never a slow zoom) |
| closer, personal | 0.8-1.5 s | hero's face or hands ON the thing, wind, speed, dry line |
| consequence | 1-2 s | the world has changed: damage, crowd cheers, something small still rolls |
Give it 15-30 % of the running time. In a short place it at the hook (as a flash of 1.5 s) **and** pay it off later, or put it at the turn.

## Make size believable
- **Compare:** person 5 studs, door 7, house 18, street lamp 13, tree 25, showpiece 60-200. Put three known sizes in one picture.
- **Low camera** (y 2-4), wide lens (fov 60-78) close to the hero, looking up; or very far away with a long lens (fov 25-35) and the hero as a dot.
- **Big = slow.** A step of a 60 stud creature takes 0.7-1.0 s. Small things around it are fast. Never let it move at human speed.
- **It touches the world:** dust ring, debris, camera jolt, lamps swing, water jumps, people look up. Nothing reacting = a toy.
- It is cut off by the frame at least once. What does not fit into the picture is huge.
- Air between: haze makes the far part paler. Light edge from behind.
- Details of normal size on it: windows, railings, ladders, birds.

## Tools (all in `BF`, all depend on time only)
```lua
-- 1. A creature or machine from own models (models/*.py, see modelling.md). Joints: at = where it sits on its parent
Q = BF.puppet({ body={"Tower"}, head={"Lamp",at={0,25,0},to="body"},
                legL={"Leg",at={-2.6,0,0},to="body"}, legR={"Leg",at={2.6,0,0},to="body"} }, {s=1.2})
P.live = function(t)                                              -- in the place function: runs on every frame
  local w,step,h,foot = BF.stomp(t, 4, 8, {0,0,-60}, {0,0,-20}, 4, {lift=1.2, roll=4})   -- heavy walk, 4 steps
  Q.pose(w, { head={3*math.sin(t*2),0,0}, legL={foot==1 and -26*h or 12*h}, legR={foot==-1 and -26*h or 12*h} })
end
-- 2. Somebody rides on it: pos may be a function of time. Also for elevators, cars, flying carpets, treadmills
who = { mia = { pos=function(t) return Q.spot("head",{-3,.05,2.6},0) end, act="cheer", shadow=false } }
-- 3. The camera flies: points on a smooth curve. at= time of the point (left out = even), look = point, name or function, roll = lean into the curve
cam = { fly={ {pos={60,34,40}, look={0,10,-40}, fov=50}, {at="L1:old", pos={22,9,6}, look={0,14,-40}, roll=-8}, {pos={5,7,-10}, look="mia", fov=40} } }
--    or fully free: fly=function(t,S) return position, look, fov, roll end        (follow a rider: position = Q.spot("head",{9,6,16}).Position)
-- 4. Curve for things: f=BF.path({{..},{..}},{loop=true,bank=30}); m:PivotTo(f(u)) ; f.len
-- 5. Time: T=BF.warp(t,{{2,2},{2.6,2.6},{3.8,2.75},{4.2,4}}) -> slow motion between 2.6 and 3.8. Use T instead of t in live / fx / joints
-- 6. Reaction (inside fx=function(BF,t,X) ... end of the shot):
BF.ring(X,t,"L2:up",{0,0,-40},{r=26})                             -- dust runs outwards
BF.debris(X,t,"L2:up",{0,1,-40},{n=40,size=1.2,power=34,color=C(120,96,84)})   -- pieces fly, bounce, stay lying. name="Crate" = whole things
BF.trail(X,t,function(t) return Q.at("head").Position end,{w=1,len=.5})
BF.speedlines(X,t,BF.ease(5,5.4,t))
BF.shake{{"L2:up",3},{5.2,1.5}}
-- 7. Something builds itself out of flying pieces (or falls apart: back=true): list = {BF.put(..),BF.put(..),..}
BF.assemble(list,t,"L3:build",1.6,{far=40})
-- 8. The world changes in front of our eyes (inside P.live): things grow, time races
BF.grow(houses,t,"L2:waited","L2.end+1.5",{from={0,0,0}})         -- list of BF.put(..), nearest first. way="rise"|"pop"|"drop", till= they leave again
BF.daylight(t,{{0,"day"},{4,"night"},{5,"morning"},{8,"golden"}}) -- light blends from mood to mood. Call it on every frame, otherwise the shot's own light returns. Between two different skies the picture jumps half way: hide that moment (cloud, wall, flash, looking down)
-- 9. Many: BF.crowd (people), BF.swarm (things that fly), BF.pile (a mountain that grows). See worlds.md
```
Positions may be `{x,y,z}` or `V(x,y,z)` everywhere. `BF.whip(a,b,t)` = movement with wind-up and overshoot, `BF.arc(from,to,t0,t1,height,t)` = throw.

## Before you accept it
`BF strip 4 8` shows 48 pictures from these seconds: the only way to judge a movement. It also warns about light jumps, things right in front of the lens and names in `keep` that leave the picture. Ask:
- Would I stop scrolling for exactly this picture? If "it is ok": bigger, lower camera, more depth, stronger light. Do not add effects first.
- Is it visible in **one** picture what is crazy here?
- Does the camera travel, and does something pass close to the lens?
- Does the world react, with sound on the frame?
- Is it still the user's story?
If the answer is no twice, take the next idea from your list instead of polishing.
