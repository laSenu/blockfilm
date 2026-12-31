-- world check: finds what looks broken. Two surfaces in the same place (they flicker) and models that hang in the air.
local BF=_G.BF local V=Vector3.new local abs,mn,mx=math.abs,math.min,math.max
local function pos(p) return string.format("{%.0f, %.0f, %.0f}",p.X,p.Y,p.Z) end
local function ax(v) return {v.X,v.Y,v.Z} end
function BF.check(P) local out={} local f=P.f local OP=OverlapParams.new() OP.FilterType=Enum.RaycastFilterType.Include OP.FilterDescendantsInstances={f} OP.MaxParts=60
  local L={} for _,p in f:GetDescendants() do if p:IsA("Part") and p.Shape==Enum.PartType.Block and p.Transparency<.9 and p.CanQuery then table.insert(L,p) end end
  local N={} for i,p in L do N[p]=i end local z=0
  for i=1,mn(#L,2500) do local a=L[i] for _,b in workspace:GetPartBoundsInBox(a.CFrame,a.Size+V(.03,.03,.03),OP) do local j=N[b] if j and j>i and (a.Color~=b.Color or a.Material~=b.Material) then
    local r=a.CFrame:ToObjectSpace(b.CFrame) local sb=ax(b.Size) local M={ax(r.RightVector),ax(r.UpVector),ax(r.LookVector)} local h={0,0,0} local ok=true
    for q=1,3 do local g=0 for k=1,3 do if abs(M[q][k])>.9998 then g=k end end if g==0 then ok=false else h[g]=sb[q]/2 end end
    if ok then local sa,c=ax(a.Size),ax(r.Position) for k=1,3 do local u,v=k%3+1,(k+1)%3+1 local lu,hu=mx(-sa[u]/2,c[u]-h[u]),mn(sa[u]/2,c[u]+h[u]) local lv,hv=mx(-sa[v]/2,c[v]-h[v]),mn(sa[v]/2,c[v]+h[v])
      if hu-lu>.25 and hv-lv>.25 then for s=-1,1,2 do if abs(s*sa[k]/2-(c[k]+s*h[k]))<.004 then local m={0,0,0} m[k]=s*(sa[k]/2+.06) m[u]=(lu+hu)/2 m[v]=(lv+hv)/2 local n={0,0,0} n[k]=s local w=a.CFrame*V(unpack(m)) local d=a.CFrame:VectorToWorldSpace(V(unpack(n)))
        if d.Y>-.9 and V(w.X,0,w.Z).Magnitude<95 and #workspace:GetPartBoundsInRadius(w,.03,OP)==0 then z+=1 if z<=5 then table.insert(out,"flicker: two surfaces in the same place at "..pos(w).." ("..a.Name.." + "..b.Name.."). Move one by 0.03") end end end end end end end end end end
  if z>5 then table.insert(out,"flicker: "..(z-5).." more of these") end
  local y=0 for _,m in f:GetChildren() do if m:IsA("Model") and not m:GetAttribute("fly") then local cf,s=m:GetBoundingBox() if s.Magnitude>.6 and s.Magnitude<90 and not m.Name:find("Cloud") and not m.Name:find("Hills") then local eig={} for _,p in m:GetDescendants() do eig[p]=true end local da=false
    for _,p in workspace:GetPartBoundsInBox(cf*CFrame.new(0,-.1,0),s+V(.3,.4,.3),OP) do if not eig[p] and p.Transparency<.95 then da=true break end end
    if not da then for _,p in m:GetChildren() do if p:IsA("BasePart") and not p.CanQuery then da=true break end end end
    if not da and P.ground then local w=m:GetPivot().Position if abs(w.Y-P.ground(w.X,w.Z))<2.5 then da=true end end if not da then y+=1 if y<=5 then table.insert(out,m.Name.." hangs in the air at "..pos(cf.Position).." (wanted? then m:SetAttribute(\"fly\",true))") end end end end end
  return out end
return "check ok"
