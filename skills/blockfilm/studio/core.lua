-- BlockFilm core. Everything lives in _G.BF. Every frame is a pure function of time: BF.frame(t).
local BF={} local L=game:GetService("Lighting") local SS=game:GetService("ServerStorage") local AS=game:GetService("AssetService")
local V,CF,C,rad=Vector3.new,CFrame.new,Color3.fromRGB,math.rad local MAT=Enum.Material local sin,cos,abs,mx,mn,ex=math.sin,math.cos,math.abs,math.max,math.min,math.exp local cl=math.clamp
local ROOT="rbxasset://blockfilm/" BF.ROOT=ROOT BF.V=V BF.CF=CF BF.C=C BF.MAT=MAT
local function A(x,y,z) return CFrame.Angles(rad(x),rad(y),rad(z)) end BF.A=A
function BF.mix(a,b,u) if typeof(a)=="number" then return a+(b-a)*u end return a:Lerp(b,u) end local mix=BF.mix
-- ease: 0 before a, 1 after b, smooth in between
function BF.ease(a,b,t) local u=cl((t-a)/(b-a),0,1) return u*u*u*(u*(u*6-15)+10) end local ease=BF.ease
-- spring: 0 -> 1 with a small satisfying overshoot, starts at a
function BF.spring(a,t,k,w) if t<=a then return 0 end local x=t-a return 1-ex(-(k or 11)*x)*cos((w or 17)*x) end
local LINK={} BF.INDEX=__INDEX__

---------------------------------------------------------------- stage: put the user's own world aside, restore it later
local LP={"ClockTime","GeographicLatitude","Brightness","Ambient","OutdoorAmbient","ColorShift_Top","ColorShift_Bottom","EnvironmentDiffuseScale","EnvironmentSpecularScale","ShadowSoftness","ExposureCompensation","FogEnd","FogStart","GlobalShadows"}
-- cached characters are taken out before anything is cleared
function BF.save() for id,f in _G.BF_CAST or {} do if not pcall(function() f.m.Parent=SS f.m.Parent=nil end) then _G.BF_CAST[id]=nil end end end
-- Studio's own mouse helpers (grid lines, handles) must not be in the film
function BF.helpers(an) local cg=game:GetService("CoreGui") BF.hidden=BF.hidden or {} if an then for x,v in BF.hidden do pcall(function() x.Visible=v end) end BF.hidden={} return end for _,n in {"DraggerUI","KojoGizmos","LightGuides","TransformTempAdornments"} do pcall(function() for _,x in cg[n]:GetDescendants() do if x:IsA("HandleAdornment") and x.Visible then if BF.hidden[x]==nil then BF.hidden[x]=true end x.Visible=false end end end) end end
function BF.open() BF.save() if _G.BF_LOCK then _G.BF_LOCK:Disconnect() _G.BF_LOCK=nil end
  local st=SS:FindFirstChild("BlockFilm_Stash") if not st then st=Instance.new("Folder") st.Name="BlockFilm_Stash" st.Parent=SS local w=Instance.new("Folder") w.Name="World" w.Parent=st local l=Instance.new("Folder") l.Name="Light" l.Parent=st
    for _,k in LP do st:SetAttribute(k,L[k]) end st:SetAttribute("CloudsOn",false)
    for _,c in workspace:GetChildren() do if not (c:IsA("Terrain") or c:IsA("Camera")) then c.Parent=w end end for _,c in L:GetChildren() do c.Parent=l end end
  local cc=workspace.Terrain:FindFirstChildOfClass("Clouds") if cc and not cc:GetAttribute("BF") then cc.Parent=st.World end
  local s=workspace:FindFirstChild("BlockFilm") if s then s:Destroy() end s=Instance.new("Folder") s.Name="BlockFilm" s.Parent=workspace BF.stage=s
  for _,k in {"BF_Atmosphere","BF_Color","BF_Bloom","BF_Rays","BF_Sky","BF_DoF"} do local o=L:FindFirstChild(k) if o then o:Destroy() end end
  local function neu(c,n) local i=Instance.new(c) i.Name=n i.Parent=L return i end
  BF.atm,BF.cc,BF.bloom,BF.rays,BF.sky,BF.dof=neu("Atmosphere","BF_Atmosphere"),neu("ColorCorrectionEffect","BF_Color"),neu("BloomEffect","BF_Bloom"),neu("SunRaysEffect","BF_Rays"),neu("Sky","BF_Sky"),neu("DepthOfFieldEffect","BF_DoF") BF.dof.Enabled=false
  settings().Rendering.EditQualityLevel=Enum.QualityLevel.Level21 L.GlobalShadows=true L.FogEnd=100000 return "stage open" end
function BF.close() BF.save() BF.helpers(true) BF.camcf=nil if _G.BF_LOCK then _G.BF_LOCK:Disconnect() _G.BF_LOCK=nil end
  local s=workspace:FindFirstChild("BlockFilm") if s then s:Destroy() end for _,c in L:GetChildren() do if c.Name:sub(1,3)=="BF_" then c:Destroy() end end
  local st=SS:FindFirstChild("BlockFilm_Stash") if st then for _,k in LP do local v=st:GetAttribute(k) if v~=nil then L[k]=v end end for _,c in st.World:GetChildren() do c.Parent=c:IsA("Clouds") and workspace.Terrain or workspace end for _,c in st.Light:GetChildren() do c.Parent=L end st:Destroy() end
  local c=workspace.CurrentCamera c.CameraType=Enum.CameraType.Fixed c.FieldOfView=70 settings().Rendering.EditQualityLevel=Enum.QualityLevel.Automatic return "stage closed, your world is back" end

---------------------------------------------------------------- models from the package folder (no upload)
_G.BF_MESHES=_G.BF_MESHES or {} local cache=_G.BF_MESHES
local function teil(n,size)
  local p=cache[n] if p then return p end
  local em=AS:CreateEditableMeshAsync(Content.fromUri(ROOT.."mesh/"..n..".mesh")) p=AS:CreateMeshPartAsync(Content.fromObject(em)) p.Name=n p.Anchored=true p.CanCollide=false p.CanTouch=false p.CanQuery=true p.Material=MAT.SmoothPlastic p.Color=Color3.new(1,1,1) cache[n]=p return p end
BF.teil=teil
-- BF.put("Sofa", CFrame at its foot, {s=scale, tint=Color3, mat=Material, shadow=false, parent=}) -> Model-like table {parts}
function BF.put(name,cf,o) o=o or {} local g=BF.INDEX[name] if not g then error("unknown model '"..name.."'. See the model list in references/worlds.md or run: bf.py gallery WORD") end local s=o.s or 1 local f=Instance.new("Model") f.Name=o.name or name
  for _,d in g do local p=teil(d[1]):Clone() p.Size=V(unpack(d[2]))*s p.CFrame=cf*CF(V(unpack(d[3]))*s) local fb=d[1]:sub(-2)=="_T" if fb and o.tint then p.Color=o.tint elseif o.wash then p.Color=o.wash end if o.mat then p.Material=o.mat end if o.shadow==false then p.CastShadow=false end if o.clear then p.Transparency=o.clear end p.Parent=f end
  f.WorldPivot=cf f.Parent=o.parent or BF.here or BF.stage return f end local put=BF.put
-- plain part. shape: "ball","cyl","wedge" or nil
function BF.part(size,cf,color,o) o=o or {} local p=Instance.new(o.shape=="wedge" and "WedgePart" or "Part") if o.shape=="ball" then p.Shape=Enum.PartType.Ball elseif o.shape=="cyl" then p.Shape=Enum.PartType.Cylinder end p.Size=size p.CFrame=cf p.Color=color or C(200,200,200) p.Material=o.mat or MAT.SmoothPlastic p.Transparency=o.clear or 0 p.Reflectance=o.shine or 0 p.Anchored=true p.CanCollide=false p.CanTouch=false p.TopSurface=0 p.BottomSurface=0 p.CastShadow=o.shadow~=false p.Name=o.name or "Part" p.Parent=o.parent or BF.here or BF.stage return p end local part=BF.part
function BF.lamp(pos,color,bright,range,o) o=o or {} local p=part(V(.1,.1,.1),CF(pos),color,{clear=1,shadow=false,parent=o.parent}) local l=Instance.new("PointLight") l.Color=color l.Brightness=bright l.Range=range l.Shadows=o.shadow==true l.Parent=p return p,l end
function BF.spot(pos,to,color,bright,angle,o) o=o or {} local p=part(V(.1,.1,.1),CFrame.lookAt(pos,to),color,{clear=1,shadow=false,parent=o.parent}) local l=Instance.new("SpotLight") l.Face=Enum.NormalId.Front l.Angle=angle or 50 l.Color=color l.Brightness=bright l.Range=mn(60,(to-pos).Magnitude*2.2) l.Shadows=o.shadow==true l.Parent=p return p,l end
-- a board with text or a picture (phone screen, note, shop sign). front = -Z side of cf
function BF.board(w,h,cf,o) o=o or {} local p=part(V(w,h,o.thick or .12),cf,o.back or C(250,248,240),{parent=o.parent,name="Board",mat=o.mat}) local g=Instance.new("SurfaceGui") g.Face=Enum.NormalId.Front g.SizingMode=Enum.SurfaceGuiSizingMode.PixelsPerStud g.PixelsPerStud=o.ppi or mn(400,1600/mx(w,h)) g.LightInfluence=o.glow and 0 or 1 g.Brightness=o.glow and (o.bright or 1.2) or 1 g.Parent=p
  if o.image then local i=Instance.new("ImageLabel") i.Size=UDim2.fromScale(1,1) i.BackgroundTransparency=1 i.Image=o.image:find("://") and o.image or ROOT.."art/"..o.image i.Parent=g end
  if o.text then local t=Instance.new("TextLabel") t.Name="Text" g.PixelsPerStud=o.ppi or cl(210/h,40,400) t.Size=UDim2.fromScale(.9,.86) t.Position=UDim2.fromScale(.05,.07) t.BackgroundTransparency=1 t.Text=o.text t.TextScaled=true t.TextColor3=o.color or C(40,34,44) t.FontFace=Font.fromEnum(o.font or Enum.Font.FredokaOne) t.Parent=g end return p end
---------------------------------------------------------------- places: each one lives in its own folder, only the active one is in the world
BF.built={} local RG=RaycastParams.new() RG.FilterType=Enum.RaycastFilterType.Include
function BF.build(key,kind,o) o=o or {} local f=Instance.new("Folder") f.Name="Place_"..key f.Parent=BF.stage BF.here=f local P={f=f,lamps={},glow={},fill={},key=key,kind=kind} if type(kind)~="function" then error("place '"..key.."': there are no ready places. Build it: "..key.." = { function(P,o) ... return {spot=BF.at(0,0)} end, light=\"day\" }   (references/worlds.md)") end P.sound=o.sound P.kind="custom" P.spots=kind(P,o) or {} if o.extra then o.extra(BF,P) end for n,c in P.spots do if typeof(c)=="CFrame" and abs(c.Y-.1)<1e-4 then P.spots[n]=CF(0,BF.height(P,c.X,c.Z)-.1,0)*c end end
  for _,p in f:GetDescendants() do if p:IsA("BasePart") and (p.Name:find("Hills") or p.Name:find("GrassF") or p.Name:find("Forest") or p.Name:find("Cloud") or p.Name=="Win" or P.ground and p:IsA("MeshPart") and p.Size.X>60 and p.Size.Z>60) then p.CanQuery=false end end
  for _,l in P.lamps do l:SetAttribute("b",l.Brightness) end BF.here=nil BF.built[key]=P return P end
-- height of the ground at x,z: hill function of the place, otherwise the highest flat thing below knee height (road, sidewalk, carpet, step)
function BF.height(P,x,z) if P.ground then return P.ground(x,z)+.02 end RG.FilterDescendantsInstances={P.f} local r=workspace:Raycast(V(x,1.35,z),V(0,-3,0),RG) return r and r.Normal.Y>.7 and r.Position.Y+.02 or .1 end
function BF.go(key) if BF.place and BF.place.key==key then return BF.place end for k,P in BF.built do P.f.Parent=k==key and BF.stage or nil end BF.place=BF.built[key] BF._lit=nil if not BF.place then error("place '"..tostring(key).."' was not built") end return BF.place end
_G.BF=BF return "core ok"
