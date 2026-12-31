-- The whole film. Times: seconds, or "L3" (line 3 starts), "L3.end", "L3:door" (the word door in line 3), each with +0.2 / -0.2
-- This example only shows how the parts work together. Build your own places for your own story (references/worlds.md).
local function street(P,o)
  BF.put("Street", CF(), {shadow=false}) BF.hills{y=-6}
  BF.row(P, {"House0","House1","House2"}, {from={-66,-6}, to={66,-6}})
  BF.row(P, {"House2","House1","House0"}, {from={66,38}, to={-66,38}})
  for i=-2,2 do BF.put("StreetLamp", CF(i*24+6,0,5)*A(0,90,0)) BF.lantern(P, V(i*24+6,11,7), C(255,206,140), 1.6, 26) end
  BF.scatter(P, {"TrashBin","CardboardBox","BushSmall"}, {n=9, area={-50,50,-3.4,-2}, gap=7, s={.7,.9}})
  -- the showpiece: something as tall as the houses looks round the corner at the last line
  local eyes={} for i=1,2 do eyes[i]=BF.part(V(3.4,3.4,3.4), CF(0,-90,0), C(255,226,120), {shape="ball",mat=BF.MAT.Neon,shadow=false}) end
  P.live=function(t) local u=BF.whip(BF.time("L5")-1.2, BF.time("L5")+.4, t) for i,e in eyes do e.CFrame=CF(-24+6*u+(i-1.5)*6, 14+17*u+math.sin(t*1.3)*.6, -20) end end
  return { corner=BF.at(-16,2,90), door=BF.at(-3,2.4,0) }
end
local function hall(P,o)
  local spots=BF.room(P, {w=20, d=14, wall=C(150,146,186), trim=C(92,88,134), windows={-5}, curtain=C(190,80,84), lamps={{2,0}}, view=function(z) BF.part(V(80,40,1),CF(0,10,z-14),C(22,26,54),{shadow=false}) end})
  BF.put("Door", CF(5,.1,-6.9)) BF.put("Cupboard", CF(-1,.1,-6)) BF.put("Rug", CF(1,.13,0), {tint=C(190,80,84)}) BF.put("Plant", CF(-8.4,.1,-5))
  BF.board(2.4,1.8, CF(-1,6.4,-6.85)*A(0,180,0), {text="KNOCK KNOCK", back=C(240,230,210)})
  return spots
end
return {
  format = "9:16",                     -- or "16:9"
  music = { {0, "mystery"}, {"L4.end", "none"}, {"L5", "epic"} },   -- tropic | mystery | calm | epic | groove | none
  cast = {
    max = { type="boy",  shirt="hoodie_yellow", pants="jeans", hair="messy", haircolor="brown", skin="warm" },
    zoe = { type="girl", shirt="sweater_blue", pants="jeans_dark", hair="long", haircolor="black", skin="light" },
  },
  places = { street = { street, light="night", sound="outside" }, home = { hall, light="inside_night", sound="room" } },
  tail = 1.4,
  shots = {
    { at=0, place="street", who={ max={ {pos="corner", to="door", by="L2", act="phone", hold={"Phone",text="12:01"}}, {at="L2+0.2", look="camera", hold=""} } },
      cam={fly={ {pos={34,30,40}, look={-10,8,-6}, fov=44}, {at="L1:door", pos={12,7,20}, look={-8,7,-6}, roll=-7}, {pos={1,4,13}, look="max", fov=40} }} },
    { at="L2+0.1", cam={size="close", on="max", angle=22, move="pull"} },
    { at="L3-0.3", place="home", trans="whip",
      who={ max={ {pos={-2.6,1.4,face=20}, act="phone", hold="Phone"}, {at="L4", act="shrug", hold="", face="brow"} },
            zoe={ {pos={2,1.2,face=-20}, act="handsonhips"} } },
      cam={size="medium", on={"max","zoe"}} },
    { at="L4", cam={size="close", on="max", angle=20} },
    { at="L4.end", who={ max={pos={-2.6,1.4,face=20}, face="worried", look="ahead"}, zoe={pos={2,1.2,face=-20}, face="wow", act="shock", look="ahead"} },
      cam={size="medium", on="zoe", angle=-15, move="push", amount=2}, sounds={ {"L4.end+0.15", "knock", 1.4} } },
    { at="L5-0.1", place="street", trans="zoom", cam={fly={ {pos={-6,3,24}, look={-18,14,-10}, fov=60}, {pos={-10,2.4,17}, look={-18,24,-12}, fov=70} }},
      sounds={ {"L5+0.1","roar",.7} }, fx=function(BF,t,X) BF.shake{{"L5+0.1",2}} end },
  },
}
