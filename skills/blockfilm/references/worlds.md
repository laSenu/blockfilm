# Worlds

**Filming in Blender?** Read this for the ideas and the order of work. The functions written as `BF.x` / Lua and the light table are for Studio; what there is in Blender stands in `blender.md`.

**There are no ready places, on purpose.** Every world is built for its story, with the tools below. That is why no two videos look alike.
A place is a function in scene.lua. x runs to the right, z towards the default camera, a person is 5.2 high.

## The way to a good world (keep this order)
1. **One sentence and one thing.** What shall one feel, and which single thing does everybody remember? ("A sleepy bay, and a lighthouse that is far too big.") No such thing: no building yet.
2. **Colour script:** 3 main colours + 1 accent that only the important thing or the hero wears. Shade is never darker of the same: it moves towards blue or violet, light towards yellow.
3. **Rough shapes in the final light.** Ground, the main thing, 3-5 big masses, hills. Light mood on. `BF sheet`. If the picture does not work now, no detail will save it.
4. **A guide for the eye:** path, river, fence, row of lamps leads to the main thing. Trees or houses left and right frame it. A street needs an END (gate, tower, hill, bend), never a hole.
5. **Middle sizes.** The most common mistake is only big and tiny. Between house and flower there must be bushes, crates, carts, signs, stairs, rocks. Group them big + middle + small, 3 or 5 together, with empty space between groups.
6. **Edges.** Nothing meets the ground naked: plinth, grass tufts, stones, dirt, a step. The same for wall/ceiling, path/meadow.
7. **Story traces:** what lies here because of THIS story? Notes, a half-eaten sandwich, a repaired fence, 40 identical parcels.
8. **Life:** three things that move by themselves (flag, smoke, birds, water, lamp swinging, somebody working far back).
9. **Look around:** `BF world` shows 8 directions and the view from above. Note the 5 weakest spots, fix them all at once, look again. Three rounds.
**Small and finished beats large and empty.** Build only what the camera sees plus 30 degrees, but close every direction with hills, trees, houses.

## A place, complete
```lua
local function hill(x,z) return 5*math.sin(x*.03)*math.cos(z*.024) end            -- above `return {`. The same formula shapes the ground model
places = { bay = { function(P,o)
    P.ground = hill                                                             -- feet, trees and scattered things follow it
    BF.put("Land", CF(), {shadow=false})  BF.hills{y=-10}                       -- own ground from models/, horizon from the shelf
    BF.put("Cottage", CF(-22,hill(-22,-10),-10)*A(0,60,0))                      -- own model
    BF.scatter(P, {"Oak","Oak2"}, {n=46, area={-120,60,-120,70}, gap=11, clump=4, keep={{0,0,14},{-22,-10,13}}})
    BF.scatter(P, {"Tuft"}, {n=260, area={-50,50,-70,50}, gap=4, shadow=false, free=function(x,z) return math.abs(x)>7 end})
    BF.crowd(P, {n=16, area={-9,9,2,20}, look={-4,-46}, act={"shock","cheer"}, from="L2:stood"})
    P.live = function(t) flag:PivotTo(...) end                                  -- every frame, depends on t only
    return { start=BF.at(0,-14,180), door=BF.at(-18,-6,30) }                    -- spots for people: x, z, face (0 = towards +z)
  end, light="golden", sound="sea" } }
```
`sound`: outside forest city room hall sea wind rain fire space crowd spooky none. `light`: see `light.md`.

## Tools
| tool | what |
|---|---|
| `BF.meadow(P,{wash=})` | quick flat meadow 480x480; `model="ForestFloor"` = forest floor. For anything better make an own ground (`ground_sheet` in `modelling.md`: hills, painted paths, beach) |
| `BF.hills{y=-4,s=1,wash=,far=true}` | three rings of hills all round; `far` = only the last one |
| `BF.scatter(P,{models},{...})` | nature and clutter without the copied look. `n`, `area={x0,x1,z0,z1}` or `ring={r0,r1}`, `gap`, `clump` (groups), `keep={{x,z,radius},..}` = free circles, `free=function(x,z)`, `s={.8,1.2}`, `tilt`, `tint={hue,sat,val}` or a list of colours. A model may be `{"RockA",s=.6}` |
| `BF.row(P,{models},{from={x,z},to={x,z},each=fn})` | closed row without gaps (houses, shops, shelves, lockers); fronts look to the right hand of somebody walking from -> to; `each(i,cf,width)` hangs signs and lamps |
| `BF.room(P,{...})` | the empty shell of a room, tight for the eye, open for the camera. `w d h`, `wall trim ceiling` colours, `floor="WoodFloor"` or `"TileFloor"`, `windows={-6,6}` or `false`, `window_w`, `view=function(z) ... end`, `panel=3.4`, `lamps={{x,z},..}`, `door=x`. Then furnish it for the story |
| `BF.pile(P,"Crate",{at=,r=,h=,n=})` | a mountain of one thing; `h.show(u)` lets it grow 0..1 |
| `BF.crowd(P,{...})` | people who live. `n area` or `at={{x,z,face},..}`, `look={x,z}`, `act={"idle","cheer"}`, `from="L4"`, `feel="cry"` or `feel={{0,"calm"},{"L9","cry"}}` (everybody's face), `cast={...}`, `to=function(i,t,cf)` for walking crowds. Up to about 60 |
| `BF.swarm(P,"Name",{n=,at=,r=,speed=})` | birds, paper, drones, fish in circles |
| `BF.fire(P,pos,size)` | burning, flickering, lighting its surroundings |
| `BF.lantern(P,pos,colour,brightness,range)` | lamp that switches itself on in evening moods. `BF.glow(P,part)` = window or sign that glows then |
| `BF.board(w,h,cf,{text=,back=,color=,glow=})` | signs, screens, posters. Front = -Z of cf, so `*A(0,180,0)` to show it to +z |
| `BF.alive(P,function(t) end)` | anything that moves by itself |
| `BF.put(model,cf,{s=,tint=,wash=,mat=,shadow=})`, `BF.part(size,cf,colour,{shape=})` | single things. `s` counts from the real size: after `put(..,{s=4})` a `model:ScaleTo(2)` means twice as big as that, not twice the original |
| `P.ground`, `P.box={min,max}`, `P.live`, `P.spots` | height of the ground, limits for the camera, movement, places for people |

**What the story is about, you model yourself** (`modelling.md`): building, vehicle, creature, machine, shop front. The shelf at the end is only small stuff to fill in.

## Outside
- Ground with height: 3-6 studs of soft hills already change everything. Path painted INTO the ground, not laid on it. Two or three greens in soft patches.
- Trees: 2-3 own kinds, sizes 0.8-1.2, in clumps with clearings, never in rows. Bushes and grass at their feet. Leaves light on the sun side, blue-green below.
- Three depths: close (blurred leaves, fence, lamp), middle (story), far (hills paler and bluer the further away).
- Water: calm blue plate slightly below the shore, lighter strip at the edge, no `shine` in low sun (it burns out). Moving glints in `live`.
- Towns: houses close together, different heights and wall colours of one family, roof overhang, **real openings with depth** (`wall`, `window`), door with a step, three zones: base, wall, roof edge. Dark quiet road, pale kerb.
- City at night: everything blue-grey, only lamps and windows warm.
## Inside
- Three zones: something in front (table edge, plant), the story in the middle, wall with window or light behind.
- Real sizes: door 4 x 7.5, passage at least 2.4, table 3.2, seat 1.9-2.2, ceiling 11-13. Rooms a bit larger than real, furniture not.
- Walls are never empty: panel, shelf, pictures, clock, cable, light. But one wall stays calm, so faces stand out.
- Light from the window plus one or two small warm lamps. Rug under the group, things on tables, one thing that is crooked.
- Wall colour unlike skin and clothes. Darker towards the floor.

## Broken? (always check, `BF sheet` and `BF world` find the first two)
Flicker (two surfaces in one place: move one by 0.03) · floating · stuck in each other · gaps or the edge of the world · wrong size next to a person · feet in the ground · mirrored signs · the same thing visibly copied · camera inside a wall.

## Light on its own, quickly
`light.md` for all moods and own light.

## The shelf: small models (BF.put, props, hold). * = tint= colours it
Size = width x height x depth, front +z, foot at y=0. `BF gallery lamp` shows a picture.

Awning* 17.0x3.3x3.5 · Backpack* 1.7x2.3x1.8 · Bed* 6.8x4.4x9.9 · Bench 6.0x3.3x2.0 · Blackboard 12.0x5.1x0.8 · Book* 1.5x0.2x2.0 · Bookshelf 5.7x8.0x1.7 · BushBig 11.6x5.4x8.5 · BushSmall 6.3x3.6x4.6 · Campfire 4.8x1.8x4.6 · CarSmall 6.2x5.6x13.5 · CarVan 6.2x5.6x13.5 · CardboardBox* 3.0x2.4x2.4 · Chair* 1.9x3.9x1.9 · Chest 4.1x3.7x3.1 · CloudA 21.0x4.1x8.9 · CloudB 30.4x4.1x9.1 · CloudC 18.4x4.6x9.7 · Counter* 4.1x3.5x2.7 · Crate 4.0x3.5x4.0 · CrateBlue 3.8x2.3x2.8 · Cupboard* 4.0x2.6x1.7 · Curtains* 8.6x8.4x0.6 · DeadTree 14.4x17.2x5.8 · DeliveryTruck 8.1x11.6x22.1 · Desk* 7.0x3.2x3.4 · Door* 5.2x8.6x1.0 · Fence 10.0x3.4x0.4 · Flame 1.7x3.4x1.7 · Flashlight 0.6x1.4x0.6 · FloorLamp* 2.7x7.2x2.7 · Flowers 3.5x1.6x4.2 · ForestFloor 160.0x0.1x160.0 · Fridge* 3.6x7.4x3.0 · FruitBowl 2.4x1.3x2.4 · Globe 1.8x2.9x1.7 · GrassA 10.6x1.3x12.0 · GrassB 11.4x1.3x11.0 · GrassField 160.0x0.1x160.0 · Gravestone 3.6x4.7x1.6 · Hydrant 1.9x3.0x1.6 · IronFence 10.7x6.4x1.3 · Lantern 0.8x2.4x0.8 · Lockers* 6.0x7.1x1.9 · Log 8.0x2.1x1.9 · Mailbox 1.4x5.8x2.6 · Mug* 1.0x0.8x0.7 · Mushrooms 2.5x1.6x1.9 · Path 10.0x0.1x40.0 · Paving 31.9x0.6x31.9 · PineA* 17.6x27.4x17.3 · PineB* 12.5x19.1x12.4 · Plant* 3.3x3.6x3.9 · Pumpkin 2.5x2.5x2.4 · Road 24.0x0.1x40.0 · PuffA PuffB PuffC (dust, smoke) 3x2.5x2.6 · RockA 8.0x4.7x5.8 · RockB 4.5x2.7x3.4 · RockC 12.6x7.9x10.1 · Rug* 10.0x0.1x7.2 · SchoolDesk* 3.6x2.9x2.4 · Sidewalk 7.8x0.9x39.9 · SignPost 7.3x8.0x0.7 · Sofa* 9.0x3.8x3.6 · StopSignBlank 2.5x8.6x0.3 · Stove* 4.0x3.4x2.6 · StreetLamp 1.9x12.9x4.1 · Stump 2.7x1.8x2.7 · TV 7.4x5.8x1.9 · Table 7.0x3.3x4.4 · Tent* 11.6x6.2x9.6 · TileFloor 32.0x0.2x32.0 · TrafficCone 2.4x2.5x2.4 · TrafficLight 1.3x14.0x6.0 · TrashBin* 2.4x3.9x2.0 · TreeA* 23.4x28.5x22.4 · TreeB* 16.8x22.9x16.4 · WheelieBin 2.8x3.8x2.8 · WindowFrame 6.9x7.2x0.9 · WoodFloor 32.0x0.2x32.0
