"""BlockFilm inside Blender: same shot language as in Roblox Studio (shots, cam, who, time tied to words).
bf.py starts this file by itself:  blender -b --python film.py -- job.json        Your scene is scene.py in the video folder.

Everything is a pure function of time: frame(t) puts world, people and camera to second t.
Measures: 1 = one stud, a person is 5.2 high.  x = right, y = UP, z = towards the viewer (like the Roblox side, NOT like Blender's own axes).
Objects you get back (part, put, ...) are normal Blender objects: move them with  place(ob, (x,y,z), turn=(0,30,0), s=1)."""
import bpy, bmesh, sys, os, json, math, re, random, struct, time as _clock, types
import numpy as np
from mathutils import Matrix, Vector
sin, cos, pi, rad = math.sin, math.cos, math.pi, math.radians
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); AS = os.path.join(ROOT, "assets")
FPS = 30; K = Matrix(((1, 0, 0, 0), (0, 0, -1, 0), (0, 1, 0, 0), (0, 0, 0, 1))); KI = K.inverted()
# ---------------------------------------------------------------- movement helpers (0..1 curves of time)
def clamp(x, a=0., b=1.): return max(a, min(b, x))
def mix(a, b, u): return a + (b - a) * u
def T(x):
    """3.2 | "L2" | "L2.end" | "L2:word" | "L2:word#2" | "start" | "end", each with +0.3 / -0.2"""
    if x is None or isinstance(x, (int, float)): return x
    off = 0.; k = str(x)
    while True:
        m = re.match(r"^(.*?)([+-]\d*\.?\d+)$", k)
        if not m: break
        off += float(m[2]); k = m[1]
    if k == "": return off
    if re.fullmatch(r"[\d.]+", k): return float(k) + off
    if k == "end": return PLAN["dur"] + off
    if k == "start": return off
    m = re.match(r"^L(\d+)(.*)$", k); L = PLAN["lines"]
    if not m or not 0 < int(m[1]) <= len(L): raise ValueError(f"time '{x}': line not found (use L1, L1.end, L1:word)")
    l, r = L[int(m[1]) - 1], m[2]
    if r == "": return l["a"] + off
    if r == ".end": return l["b"] + off
    w, _, n = r[1:].partition("#"); nm = lambda q: re.sub(r"[^\w']", "", q.lower()); hit = [q for q in l["words"] if nm(q["w"]) == nm(w)]
    if len(hit) < int(n or 1): raise ValueError(f"time '{x}': the word is not in line {m[1]}: {l['text']}")
    return hit[int(n or 1) - 1]["a"] + off
def ease(a, b, t):
    """0 before a, 1 after b, soft start and soft stop"""
    a, b = T(a), T(b); u = clamp((t - a) / max(1e-6, b - a)); return u * u * u * (u * (u * 6 - 15) + 10)
def spring(a, t, k=11, w=17):
    """0 -> 1 with a small satisfying overshoot, starts at a"""
    x = t - T(a); return 0. if x <= 0 else 1 - math.exp(-k * x) * cos(w * x)
def whip(a, b, t):
    """slow start, very fast middle, soft landing: hits, whips, things that shoot into place"""
    a, b = T(a), T(b); u = clamp((t - a) / max(1e-6, b - a)); return 4 * u ** 3 if u < .35 else 1 - (1 - u) ** 4 * (1 - 4 * .35 ** 3) / .65 ** 4
def drop(a, t, high, g=60., bounce=.12):
    """height of something that falls from 'high' and bounces once or twice"""
    z = t - T(a)
    if z < 0: return high
    y = high - g * z * z
    if y >= 0: return y
    q = z - (high / g) ** .5; return abs(sin(q * 11)) * math.exp(-q * 6) * high * bounce
def wob(t, f=.3, seed=0.):
    """calm endless drifting between about -1 and 1"""
    return (sin(6.283 * f * t + seed) + .6 * sin(6.283 * f * 1.71 * t + seed * 2.3)) / 1.6
def shake(L):
    """shake([("L4:boom", 1.5)]) in fx: the camera is hit at this moment"""
    global SHAKE; SHAKE = [(T(a), k) for a, k in L]
SHAKE = []
# ---------------------------------------------------------------- matrices in stage measures
def Rx(a): return Matrix.Rotation(rad(a), 4, "X")
def Ry(a): return Matrix.Rotation(rad(a), 4, "Y")
def Rz(a): return Matrix.Rotation(rad(a), 4, "Z")
def ang(x=0, y=0, z=0): return Rx(x) @ Ry(y) @ Rz(z)
def mov(x, y=None, z=None): return Matrix.Translation(Vector(x) if y is None else Vector((x, y, z)))
def scl(s): s = (s, s, s) if isinstance(s, (int, float)) else s; return Matrix.Diagonal((max(1e-4, s[0]), max(1e-4, s[1]), max(1e-4, s[2]), 1))
def at(pos=(0, 0, 0), turn=(0, 0, 0), s=1): return mov(pos) @ (Ry(turn) if isinstance(turn, (int, float)) else ang(*turn)) @ scl(s)
def setm(ob, M): ob.matrix_basis = K @ M @ KI
def getm(ob): return KI @ ob.matrix_basis @ K
def place(ob, pos=(0, 0, 0), turn=(0, 0, 0), s=1):
    """move an object: pos in stage measures, turn = degrees (or one number: around the upright axis), s = scale (number or x,y,z: squash)"""
    M = pos if isinstance(pos, Matrix) else at(pos, turn, s)
    if isinstance(ob, Thing): ob.move(M)
    else: setm(ob, M @ ob_off(ob))
    return ob
def ob_off(ob): o = ob.get("off"); return mov(*o) if o else Matrix()
class Thing:
    """several objects that move together (what put() gives back)"""
    def __init__(s, name, parts, wide=1.): s.name, s.parts, s.M, s.wide = name, parts, Matrix(), wide       # parts: [(object, matrix inside)]
    def move(s, M): s.M = M; [setm(o, M @ m) for o, m in s.parts]
    def show(s, on): [vis(o, on) for o, _ in s.parts]
def vis(ob, on):
    if isinstance(ob, Thing): return ob.show(on)
    if ob.hide_render == on: ob.hide_render = not on; ob.hide_viewport = not on
# ---------------------------------------------------------------- colours, materials
def lin(c):
    if isinstance(c, str):
        c = c.lstrip("#"); c = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
    elif max(c) > 1: c = [x / 255 for x in c]
    return tuple(x / 12.92 if x <= .04045 else ((x + .055) / 1.055) ** 2.4 for x in c[:3])
MATS = {}
def image(path):
    q = path if os.path.isabs(path) else next((p for p in (os.path.abspath(os.path.join("art", path)), os.path.join(AS, path)) if os.path.exists(p)), path)
    if not os.path.exists(q): raise ValueError(f"picture '{path}' not found (put it into the folder art/)")
    return bpy.data.images.load(q, check_existing=True)
def material(color="#ffffff", vc=False, img=None, glow=0., clear=0., rough=.62, skin=None, metal=0., name=None):
    key = (str(color), vc, img, glow, clear, rough, str(skin), metal)
    if key in MATS: return MATS[key]
    m = bpy.data.materials.new(name or "bf"); m.use_nodes = True; N, L = m.node_tree.nodes, m.node_tree.links; b = next(n for n in N if n.type == "BSDF_PRINCIPLED"); c = (*lin(color), 1)
    b.inputs["Base Color"].default_value = c; b.inputs["Roughness"].default_value = rough; b.inputs["Metallic"].default_value = metal; b.inputs["Specular IOR Level"].default_value = .3; out = None
    if vc:
        a = N.new("ShaderNodeVertexColor"); a.layer_name = "Col"; mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.blend_type = "MULTIPLY"; mx.inputs[0].default_value = 1; L.new(a.outputs[0], mx.inputs[6]); mx.inputs[7].default_value = c; out = mx.outputs[2]
    if img:
        i = N.new("ShaderNodeTexImage"); i.image = image(img); i.extension = "EXTEND"
        if skin is not None: mx = N.new("ShaderNodeMix"); mx.data_type = "RGBA"; mx.inputs[6].default_value = (*lin(skin), 1); L.new(i.outputs[0], mx.inputs[7]); L.new(i.outputs[1], mx.inputs[0]); out = mx.outputs[2]      # clothes over skin
        else: out = i.outputs[0]; L.new(i.outputs[1], b.inputs["Alpha"]); m.surface_render_method = "BLENDED"
    if out: L.new(out, b.inputs["Base Color"])
    if glow:
        b.inputs["Emission Strength"].default_value = glow; b.inputs["Emission Color"].default_value = c
        if out: L.new(out, b.inputs["Emission Color"])
    if clear: b.inputs["Alpha"].default_value = 1 - clear; m.surface_render_method = "BLENDED"
    MATS[key] = m; return m
# ---------------------------------------------------------------- geometry
HOME = None      # collection new things land in
def add(name, mesh, mat, M=None, shadow=True, col=None):
    o = bpy.data.objects.new(name, mesh); (col or HOME or bpy.context.scene.collection).objects.link(o)
    if mat is not None:
        if len(mesh.materials) == 0: mesh.materials.append(None)
        o.material_slots[0].link = "OBJECT"; o.material_slots[0].material = mat
    o.visible_shadow = shadow; o.rotation_mode = "QUATERNION"
    if M is not None: setm(o, M)
    return o
def mesh_from(name, v, f, colors=None, smooth=True, normals=None):
    v = np.asarray(v, float); m = bpy.data.meshes.new(name); m.from_pydata(np.stack([v[:, 0], -v[:, 2], v[:, 1]], 1).tolist(), [], [list(map(int, x)) for x in f]); m.update()
    m.polygons.foreach_set("use_smooth", [smooth] * len(m.polygons))
    if colors is not None: a = m.color_attributes.new("Col", "BYTE_COLOR", "POINT"); a.data.foreach_set("color_srgb", np.concatenate([np.clip(colors, 0, 1), np.ones((len(v), 1))], 1).astype(np.float32).ravel())
    if normals is not None: n = np.asarray(normals, float); m.normals_split_custom_set_from_vertices(np.stack([n[:, 0], -n[:, 2], n[:, 1]], 1).tolist())
    return m
PRIM = {}
def prim(shape, size, r=None):
    w, h, d = size; k = (shape, round(w, 3), round(h, 3), round(d, 3), r)
    if k in PRIM: return PRIM[k]
    b = bmesh.new()
    if shape == "ball": bmesh.ops.create_icosphere(b, subdivisions=4, radius=.5); bmesh.ops.scale(b, vec=(w, d, h), verts=b.verts)
    elif shape == "cyl": bmesh.ops.create_cone(b, cap_ends=True, segments=40, radius1=.5, radius2=.5, depth=1); bmesh.ops.scale(b, vec=(w, d, h), verts=b.verts)      # stands upright
    elif shape == "cone": bmesh.ops.create_cone(b, cap_ends=True, segments=40, radius1=.5, radius2=0.001, depth=1); bmesh.ops.scale(b, vec=(w, d, h), verts=b.verts)
    else:
        bmesh.ops.create_cube(b, size=1); bmesh.ops.scale(b, vec=(w, d, h), verts=b.verts)
        if shape == "wedge": top = [v for v in b.verts if v.co.z > 0 and v.co.y < 0]; bmesh.ops.delete(b, geom=top, context="VERTS"); bmesh.ops.holes_fill(b, edges=b.edges); bmesh.ops.convex_hull(b, input=b.verts)
    r = min(w, h, d) * .12 if r is None and shape not in ("ball", "cone") else r or 0; r = min(r, .12 if shape != "ball" else 0, min(w, h, d) * .45)
    if r > .004 and shape != "ball": bmesh.ops.bevel(b, geom=[e for e in b.edges if len(e.link_faces) == 2 and e.calc_face_angle(0) > .7], offset=r, segments=3, profile=.5, affect="EDGES", clamp_overlap=True)
    bmesh.ops.recalc_face_normals(b, faces=b.faces); m = bpy.data.meshes.new(shape); b.to_mesh(m); b.free(); m.polygons.foreach_set("use_smooth", [True] * len(m.polygons))
    if shape != "ball": weighted(m)
    PRIM[k] = m; return m
def weighted(m):
    """flat faces stay flat, only the rounded edges are smooth"""
    n = len(m.vertices); N = np.zeros((n, 3))
    for p in m.polygons:
        for i in p.vertices: N[i] += np.array(p.normal) * p.area ** 2
    ln = np.linalg.norm(N, axis=1, keepdims=True); m.normals_split_custom_set_from_vertices((N / np.maximum(ln, 1e-12)).tolist())
def part(size, pos=(0, 0, 0), color="#c8c8c8", shape="box", turn=(0, 0, 0), glow=0., clear=0., shadow=True, rough=.62, r=None, metal=0., name="Part"):
    """simple solid: box | ball | cyl (upright) | cone | wedge. pos = its MIDDLE"""
    size = (size,) * 3 if isinstance(size, (int, float)) else size; return add(name, prim(shape, size, r), material(color, glow=glow, clear=clear, rough=rough, metal=metal), at(pos, turn), shadow)
INDEX, LOADED = {}, {}
def _index():
    for l in open(os.path.join(ROOT, "studio", "mesh_index.lua"), encoding="utf8"):
        m = re.match(r'\["(\w+)"\]=\{(.*)\},?\s*$', l.strip())
        if m: INDEX[m[1]] = [(a, [float(x) for x in g.split(",")], [float(x) for x in o.split(",")], os.path.join(AS, "mesh")) for a, g, o in re.findall(r'\{"(\w+)",\{([^}]*)\},\{([^}]*)\}\}', m[2])]
    f = "models/_built/index.json"
    if os.path.exists(f): J = json.load(open(f))["index"]; INDEX.update({n: [(a, g, o, os.path.abspath("models/_built")) for a, g, o in v] for n, v in J.items()})
def load_mesh(n, size, folder):
    if n in LOADED: return LOADED[n]
    b = open(os.path.join(folder, n + ".mesh"), "rb").read(); b = b[b.index(b"\n") + 1:]; _, vs, _, nv, nf = struct.unpack("<HBBII", b[:12])
    a = np.frombuffer(b, dtype=[("p", "<f4", 3), ("n", "<f4", 3), ("t", "<f4", 2), ("g", "u1", 4), ("c", "u1", 4)], count=nv, offset=12); f = np.frombuffer(b, "<u4", nf * 3, 12 + nv * vs).reshape(-1, 3); g = np.ptp(a["p"], axis=0); g[g < 1e-6] = 1
    m = mesh_from(n, a["p"] * (np.array(size) / g), f, a["c"][:, :3] / 255., True, a["n"]); LOADED[n] = m; return m
def put(name, pos=(0, 0, 0), turn=(0, 0, 0), s=1, tint=None, shadow=True, glow=0.):
    """a model from the shelf or from models/*.py, pos = its foot. Shelf: bf.py gallery (Roblox) or the list in references/worlds.md"""
    if name not in INDEX: near = [k for k in INDEX if name.lower()[:4] in k.lower()]; raise ValueError(f"unknown model '{name}'." + (f" Similar: {', '.join(near)}" if near else " There is: " + ", ".join(sorted(INDEX))))
    P = []; w = 0
    for n, g, o, d in INDEX[name]: P.append((add(n, load_mesh(n, g, d), material(tint if tint and n.endswith("_T") else "#ffffff", vc=True, glow=glow), None, shadow), mov(*o))); w = max(w, g[0])
    t = Thing(name, P, w); t.move(pos if isinstance(pos, Matrix) else at(pos, turn, s)); return t
FONT = None
def board(w, h, pos=(0, 0, 0), text=None, img=None, back="#fff6d6", color="#2b2230", turn=(0, 0, 0), glow=0., thick=.08):
    """a plate with words or a picture on its front (+z side): sign, note, phone screen"""
    global FONT; P = [(add("Board", prim("box", (w, h, thick), .02), material(back, glow=glow if not img else 0)), Matrix())]
    if img: m = mesh_from("Pic", [(-w * .48, -h * .48, 0), (w * .48, -h * .48, 0), (w * .48, h * .48, 0), (-w * .48, h * .48, 0)], [(0, 1, 2, 3)]); u = m.uv_layers.new(); [setattr(u.data[i], "uv", q) for i, q in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]; P.append((add("Pic", m, material(img=img, glow=glow), None, False), mov(0, 0, thick / 2 + .01)))
    if text:
        FONT = FONT or bpy.data.fonts.load(os.path.join(AS, "font", "Nunito.ttf")); c = bpy.data.curves.new("Text", "FONT"); c.body = text; c.font = FONT; c.align_x = "CENTER"; c.align_y = "CENTER"; c.size = 1; c.offset = .03; o = bpy.data.objects.new("Text", c); bpy.context.scene.collection.objects.link(o); bpy.context.view_layer.update(); d = o.dimensions
        z = min(w * .86 / max(.01, d.x), h * .8 / max(.01, d.y)); me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); X = np.array([v.co for v in me.vertices]).reshape(-1, 3); mi = (X.max(0) + X.min(0)) / 2 if len(X) else np.zeros(3)
        for v in me.vertices: v.co = ((v.co.x - mi[0]) * z, 0, (v.co.y - mi[1]) * z)
        P.append((add("Text", me, material(color, glow=glow and glow * 1.5), None, False), mov(0, 0, thick / 2 + .012)))
    t = Thing("Board", P, w); t.move(pos if isinstance(pos, Matrix) else at(pos, turn)); return t
def lamp(pos, color="#ffd28c", power=1., size=.5, turn=None, spot=None):
    """light in the picture. power 1 = a cosy lamp, 5 = a street lamp. spot=60 + turn: a cone of light"""
    l = bpy.data.lights.new("Lamp", "SPOT" if spot else "POINT"); l.color = lin(color); l.energy = 900 * power; l.shadow_soft_size = size
    if spot: l.spot_size = rad(spot); l.spot_blend = .6
    o = bpy.data.objects.new("Lamp", l); (HOME or bpy.context.scene.collection).objects.link(o); o.matrix_basis = K @ mov(pos) @ (ang(*(turn or (-90, 0, 0)))); o["power"] = power; return o
def room(P, w=20., d=14., h=10.5, wall="#cfc4e0", floor="#8a6a56", trim=None, ceiling="#f2ece4", window=(), view="#9cc8f0", glow=.6, front=9.):
    """floor, three walls, ceiling. The side towards the camera stays open (front = room for the camera). window = [x, ...] in the back wall.  Middle = (0,0), back wall at z = -d/2"""
    trim = trim or "#ffffff"; L = [-w / 2] + sorted(window) + [w / 2]; b = -d / 2
    part((w, .6, d + front), (0, -.3, front / 2), floor, r=0); part((w + .8, .5, d + front), (0, h + .25, front / 2), ceiling, r=0)
    for s in (-1, 1): part((.4, h, d + front), (s * (w / 2 + .2), h / 2, front / 2), wall, r=0); part((.25, .8, d + front), (s * (w / 2 - .1), .4, front / 2), trim)
    x0 = -w / 2; k, H, y = 4., 4.4, 6.
    for x in sorted(window) + [None]:
        x1 = w / 2 if x is None else x - k / 2; part((x1 - x0, h, .4), ((x0 + x1) / 2, h / 2, b - .2), wall, r=0)
        if x is not None:
            part((k, y - H / 2, .4), (x, (y - H / 2) / 2, b - .2), wall, r=0); part((k, h - y - H / 2, .4), (x, (h + y + H / 2) / 2, b - .2), wall, r=0); part((k + .1, H + .1, .05), (x, y, b - .55), view, glow=glow, shadow=False, r=0); x0 = x + k / 2
            for u, v, a, c in ((0, H / 2, k + .6, .35), (0, -H / 2, k + 1, .35), (-k / 2, 0, .35, H), (k / 2, 0, .35, H), (0, 0, .16, H), (0, 0, k, .16)): part((a, c, .5), (x + u, y + v, b - .05), trim)
    part((w, .8, .25), (0, .4, b + .1), trim); part((w, .4, .3), (0, h - .2, b + .1), trim); P.box = (-w / 2, w / 2, b, d / 2 + front); P.indoor = True
def scatter(names, n, area, gap=4., seed=1, s=(.85, 1.2), free=(), y=0.):
    """n models at irregular places in area (x0,x1,z0,z1); free = [(x,z,radius)] stays empty"""
    r = random.Random(seed); L = []; k = 0; height = y if callable(y) else (lambda x, z: y)
    while len(L) < n and k < n * 60:
        k += 1; x, z = r.uniform(*area[:2]), r.uniform(*area[2:])
        if all(math.hypot(x - a, z - b) > gap for a, b in L) and all(math.hypot(x - a, z - b) > c for a, b, c in free): L.append((x, z)); put(r.choice(names), (x, height(x, z), z), r.uniform(0, 360), r.uniform(*s))
    return L
# ---------------------------------------------------------------- light and sky
# sun: colour, strength, height, direction (0 = from the front, 90 = from the right) | sky: above, horizon, ground, strength | key: soft light on faces | cube: painted sky
MOOD = dict(day=dict(sun=("#fff1d8", 4.2, 48, 38), sky=("#5d9ff0", "#cfe6f5", "#a9a08c", .95), key=.55, cube="day"),
    morning=dict(sun=("#ffd9a8", 3.6, 22, 62), sky=("#7fb2ea", "#ffe3c4", "#a89a8c", .85), key=.6, cube="day"),
    golden=dict(sun=("#ffae62", 4.6, 14, 66), sky=("#6b74c8", "#ffb98a", "#8a6a70", .75), key=.75, cube="sunset"),
    night=dict(sun=("#9db4ff", 1.7, 42, -40), sky=("#2a3a8c", "#5264bc", "#2c3262", .7), key=.6, cube="night", cool=True),
    inside=dict(sun=("#fff0da", 2.6, 40, 40), sky=("#c9d6ee", "#f3e6d6", "#b09a86", .75), key=.6, cube="day"),
    inside_night=dict(sun=("#8fa4ff", .5, 40, -40), sky=("#3c4286", "#6a6098", "#54465e", .75), key=.7, cube="night", cool=True))
SKY = {}
def cube(n):
    """painted sky around everything, seen by the camera only"""
    if n in SKY or not n: return
    c = bpy.data.collections.new("Sky_" + n); bpy.context.scene.collection.children.link(c); R = 900.; e = R * 1.001; L = []
    for k, q in dict(Ft=((-e, -e, -R), (e, -e, -R), (e, e, -R), (-e, e, -R)), Bk=((e, -e, R), (-e, -e, R), (-e, e, R), (e, e, R)), Lf=((-R, -e, e), (-R, -e, -e), (-R, e, -e), (-R, e, e)), Rt=((R, -e, -e), (R, -e, e), (R, e, e), (R, e, -e)), Up=((-e, R, -e), (e, R, -e), (e, R, e), (-e, R, e)), Dn=((-e, -R, e), (e, -R, e), (e, -R, -e), (-e, -R, -e))).items():
        m = mesh_from("Sky" + k, q, [(0, 1, 2, 3)]); u = m.uv_layers.new(); [setattr(u.data[i], "uv", x) for i, x in enumerate(((0, 0), (1, 0), (1, 1), (0, 1)))]
        ma = bpy.data.materials.new("Sky" + k); ma.use_nodes = True; N = ma.node_tree.nodes; N.clear(); i = N.new("ShaderNodeTexImage"); i.image = image(f"sky/{n}_{k}.jpg"); i.extension = "EXTEND"; em = N.new("ShaderNodeEmission"); o = N.new("ShaderNodeOutputMaterial"); ma.node_tree.links.new(i.outputs[0], em.inputs[0]); ma.node_tree.links.new(em.outputs[0], o.inputs[0])
        x = add("Sky" + k, m, ma, Matrix(), False, c); x.visible_diffuse = x.visible_glossy = x.visible_transmission = x.visible_volume_scatter = False; L.append(x)
    SKY[n] = L
def light(name):
    """switch the light mood: a name of MOOD or an own dict (missing values come from 'day')"""
    M = dict(key=.4) if name == "own" else MOOD["day"] | name if isinstance(name, dict) else MOOD.get(name)
    if M is None: raise ValueError(f"unknown light '{name}'. There is: {', '.join(MOOD)} or an own dict")
    if LIT.get("now") == str(name) or name == "own": return M
    LIT["now"] = str(name); c, e, up, az = M["sun"]; S = LIT["sun"]; S.data.color = lin(c); S.data.energy = e; S.data.angle = rad(M.get("soft", 2.5)); a, h = rad(az), rad(up); d = Vector((sin(a) * cos(h), sin(h), cos(a) * cos(h))); S.matrix_basis = Matrix.LocRotScale((K @ mov(d * 60)).translation, (K.to_3x3() @ d).to_track_quat("Z", "Y"), None)
    for n, v in zip(("up", "mid", "low"), M["sky"]): LIT[n].outputs[0].default_value = (*lin(v), 1)
    LIT["bg"].inputs[1].default_value = M["sky"][3]; cube(M.get("cube")); [[vis(o, k == M.get("cube")) for o in L] for k, L in SKY.items()]; return M
LIT = {}
def studio():
    """empty stage, sun, sky light, soft light for faces, render settings"""
    s = bpy.context.scene; k = bpy.data.lights.new("FaceLight", "AREA"); k.size = 5; k.use_shadow = False; LIT["key"] = bpy.data.objects.new("FaceLight", k); s.collection.objects.link(LIT["key"])
    if BASE and all((v[1] if isinstance(v, (tuple, list)) and len(v) > 1 else "own") == "own" for v in FILM["places"].values()): return
    w = bpy.data.worlds.new("BF"); s.world = w; w.use_nodes = True; N, L = w.node_tree.nodes, w.node_tree.links; N.clear(); g = N.new("ShaderNodeTexCoord"); x = N.new("ShaderNodeSeparateXYZ"); L.new(g.outputs["Generated"], x.inputs[0]); last = None
    for n in ("up", "mid", "low"): LIT[n] = N.new("ShaderNodeRGB"); LIT[n].name = n
    def ramp(a, b): r = N.new("ShaderNodeMapRange"); r.interpolation_type = "SMOOTHSTEP"; r.inputs[1].default_value, r.inputs[2].default_value = a, b; L.new(x.outputs[2], r.inputs[0]); return r.outputs[0]
    def misch(f, a, b): m = N.new("ShaderNodeMix"); m.data_type = "RGBA"; L.new(f, m.inputs[0]); L.new(a, m.inputs[6]); L.new(b, m.inputs[7]); return m.outputs[2]
    c = misch(ramp(-.25, .02), LIT["low"].outputs[0], misch(ramp(0, .75), LIT["mid"].outputs[0], LIT["up"].outputs[0])); LIT["bg"] = b = N.new("ShaderNodeBackground"); o = N.new("ShaderNodeOutputWorld"); L.new(c, b.inputs[0]); L.new(b.outputs[0], o.inputs[0])
    l = bpy.data.lights.new("Sun", "SUN"); LIT["sun"] = bpy.data.objects.new("Sun", l); s.collection.objects.link(LIT["sun"])
def settings(F, q):
    """q = draft | sheet | final"""
    s = bpy.context.scene; r = s.render
    for e in ("BLENDER_EEVEE", "BLENDER_EEVEE_NEXT"):
        try: r.engine = e; break
        except TypeError: pass
    W, H = (1920, 1080) if F["format"] == "16:9" else (1080, 1920); r.resolution_x, r.resolution_y = W, H; r.resolution_percentage = dict(draft=50, sheet=40, final=100)[q]; r.fps = FPS; r.film_transparent = False
    e = s.eevee; e.taa_render_samples = dict(draft=12, sheet=16, final=int(F.get("samples", 24)))[q]
    for a, v in dict(use_raytracing=True, use_shadows=True, shadow_ray_count=2 if q == "final" else 1, shadow_step_count=6, use_fast_gi=True, fast_gi_distance=6., use_shadow_jitter_viewport=False).items():
        try: setattr(e, a, v)
        except (AttributeError, TypeError): pass
    v = s.view_settings
    for n in [F["view"]] if F.get("view") else [] if BASE else ["Khronos PBR Neutral", "Standard"]:
        try: v.view_transform = n; break
        except TypeError: pass
    v.exposure = F.get("exposure", v.exposure if BASE else 0.); i = r.image_settings
    try: i.media_type = "IMAGE"
    except Exception: pass
    i.file_format = "JPEG"; i.quality = 95; i.color_mode = "RGB"
# ---------------------------------------------------------------- people: classic block bodies with own clothes, faces and hair
SKIN = dict(light="#fad4b2", warm="#f6c8a0", tan="#e0ac80", brown="#a87250", dark="#704a36"); HAIRC = dict(brown="#5c3a28", black="#221e26", blond="#f0c870", red="#c4522c", white="#ececf0", teal="#18a0aa", pink="#f082aa", purple="#7e54be")
def ring_body(w, h, d, r=.09, prof=None, n=5, rv=None):
    """rounded block, optional waist: prof(u 0..1 from bottom) -> (width factor, depth factor)"""
    r = min(r, w * .49, d * .49, h * .49); v = rv or r; L = [(-h / 2 + v * (1 - sin(a)), v * (1 - cos(a))) for a in np.linspace(pi / 2, 0, n)] + [(y, 0) for y in np.linspace(-h / 2 + v, h / 2 - v, 11 if prof else 2)[1:-1]] + [(h / 2 - v * (1 - sin(a)), v * (1 - cos(a))) for a in np.linspace(0, pi / 2, n)]; V, F = [], []; m = 0
    for y, i in L:
        fw, fd = prof((y + h / 2) / h) if prof else (1, 1); a, b = w * fw / 2 - i, d * fd / 2 - i; q = max(r - i, .0005); P = [(sx * (a - q) + q * cos(t), y, sz * (b - q) + q * sin(t)) for k, (sx, sz) in enumerate(((1, 1), (-1, 1), (-1, -1), (1, -1))) for t in np.linspace(k * pi / 2, (k + 1) * pi / 2, n)]; m = len(P); V += P
    for k in range(len(L) - 1): F += [(k * m + j, (k + 1) * m + j, (k + 1) * m + (j + 1) % m, k * m + (j + 1) % m) for j in range(m)]
    F += [tuple(range(m)), tuple(range((len(L) - 1) * m, len(L) * m))[::-1]]; return np.array(V), F
# regions of the classic 585 x 559 clothes picture: side -> x, y, w, h
TORSO = dict(F=(231, 74, 128, 128), R=(165, 74, 64, 128), L=(361, 74, 64, 128), B=(427, 74, 128, 128), U=(231, 8, 128, 64), D=(231, 204, 128, 64))
RLIMB = dict(L=(19, 355, 64, 128), B=(85, 355, 64, 128), R=(151, 355, 64, 128), F=(217, 355, 64, 128), U=(217, 289, 64, 64), D=(217, 485, 64, 64)); LLIMB = dict(F=(308, 355, 64, 128), L=(374, 355, 64, 128), B=(440, 355, 64, 128), R=(506, 355, 64, 128), U=(308, 289, 64, 64), D=(308, 485, 64, 64))
def limb(name, w, h, d, reg, prof=None, r=.09, rv=None):
    V, F = ring_body(w, h, d, r, prof, 5 if not rv else 9, rv); m = mesh_from(name, V, F); bm = bmesh.new(); bm.from_mesh(m); bmesh.ops.recalc_face_normals(bm, faces=bm.faces); bm.to_mesh(m); bm.free(); weighted(m)
    if reg:
        u = m.uv_layers.new(name="UV")
        for p in m.polygons:
            nx, nz, ny = p.normal.x, -p.normal.y, p.normal.z; k = ("R" if nx > 0 else "L") if abs(nx) >= max(abs(ny), abs(nz)) else ("U" if ny > 0 else "D") if abs(ny) > abs(nz) else ("B" if nz > 0 else "F"); X, Y, W, H = reg[k]
            for li in p.loop_indices:
                c = m.vertices[m.loops[li].vertex_index].co; x, y, z = c.x / w, c.z / h, -c.y / d; a, b = dict(F=(.5 - x, .5 - y), B=(.5 + x, .5 - y), R=(.5 - z, .5 - y), L=(.5 + z, .5 - y), U=(.5 - x, .5 - z), D=(.5 - x, .5 + z))[k]; e = .015; u.data[li].uv = ((X + W * clamp(a, e, 1 - e)) / 585, 1 - (Y + H * clamp(b, e, 1 - e)) / 559)
    return m
def waist(u):
    s = 1 - .19 * math.exp(-((u - .42) / .22) ** 2) - .05 * math.exp(-((u - 1) / .2) ** 2); return s, 1 - .12 * math.exp(-((u - .40) / .24) ** 2)
def hair_mesh(style):
    """hair modelled from soft tufts melted into one piece (own shapes, nothing from a catalog). Head block: 1.25 wide, front = -z"""
    k = "hair_" + style
    if k in PRIM: return PRIM[k]
    B = []; r = random.Random(5)
    def ball(p, s): B.append((p, s))
    def tuft(p, d, l, a, curl=0., flat=1.):
        d = Vector(d).normalized(); p = Vector(p); n = max(4, int(l / .075))
        for i in range(n + 1): u = i / n; q = p + d * l * u + Vector((0, -curl * u * u, 0)); s = a * (1 - u * .82); ball(q, (s, s * flat, s))
    ball((0, .30, .09), (.735, .53, .70))      # cap
    ball((0, .02, .30), (.72, .62, .50))
    girl = style in ("bob", "long", "ponytail", "twin")
    if style in ("messy", "short"):
        a = 1. if style == "messy" else .55
        for i in range(9): x = -.56 + i * .14; tuft((x, .60, -.50), (x * .9 + (.25 if i % 2 else -.1), -.55 - .25 * (i % 2), -.55), .40 * (.7 + .3 * a), .155)
        for i in range(17): w = i * 2.4; q = .25 + .4 * (i / 17); tuft((sin(w) * q, .72 - q * .25, .1 + cos(w) * q), (sin(w) * 1.2 + .3, .85 - q * .9, cos(w) * 1.1 + .25), (.42 + .2 * r.random()) * a, .19)
        for s in (-1, 1): [tuft((s * .60, .35 - .1 * i, -.32 + .22 * i), (s * .35, -.8, -.12), .42, .13) for i in range(4)]
        for i in range(6): tuft((-.5 + .2 * i, .12, .68), ((i - 2.5) * .1, -.9, .35), .46 * (.6 + .4 * a), .17)
    else:
        for i in range(8): x = -.52 + i * .15; tuft((x, .64, -.50), (x * .35 + .12, -.95, -.30), .40 + .03 * (i % 3), .15)
        l = dict(bob=.72, long=1.75, ponytail=.42, twin=.42, soft=.55)[style]
        for s in (-1, 1): [tuft((s * .64, .40, -.36 + .2 * i), (s * .10, -1, .02), l * (.62 if not i else .8 + .07 * i) if girl else l, .17 - .012 * i, 0, 1) for i in range(4)]
        for i in range(8): x = -.56 + .16 * i; tuft((x, .30, .60), (x * .12, -1, .16), l + (.10 if i % 2 else 0) + .1, .20)
        if style == "ponytail": ball((0, .62, .84), (.17, .17, .17)); [tuft((0, .60, .92), (x, -.62, .55 + .1 * y), 1.45, .25, .55) for x, y in ((0, 0), (.13, 1), (-.13, 1), (0, -1))]
        if style == "twin":
            for s in (-1, 1): ball((s * .78, .42, .22), (.16, .16, .16)); [tuft((s * .84, .40, .24), (s * (.55 + .1 * i), -.8, .06 * i), 1.35, .24, .35) for i in (-1, 0, 1)]
        if style == "soft":
            for i in range(9): w = i * .7; tuft((sin(w) * .4, .62, .1 + cos(w) * .4), (sin(w), .25, cos(w)), .3, .22)
    bm = bmesh.new()
    for p, s in B: q = bmesh.ops.create_icosphere(bm, subdivisions=2, radius=1)["verts"]; bmesh.ops.scale(bm, vec=(s[0], s[2], s[1]), verts=q); bmesh.ops.translate(bm, vec=(p[0], -p[2], p[1]), verts=q)
    me = bpy.data.meshes.new(k); bm.to_mesh(me); bm.free(); o = bpy.data.objects.new(k, me); bpy.context.scene.collection.objects.link(o); m = o.modifiers.new("r", "REMESH"); m.mode = "VOXEL"; m.voxel_size = .045; m = o.modifiers.new("s", "SMOOTH"); m.iterations = 3; m.factor = .5; bpy.context.view_layer.update()
    R = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get())); bpy.data.objects.remove(o); R.name = k; R.polygons.foreach_set("use_smooth", [True] * len(R.polygons)); PRIM[k] = R; return R
class Person:
    def __init__(f, n, s):
        global HOME; f.n, f.spec = n, s; ty = s.get("type", "boy"); f.girl = ty == "girl"; f.sc = s.get("scale", .82 if ty == "kid" else 1.); HOME = f.col = bpy.data.collections.new("Person_" + n); bpy.context.scene.collection.children.link(f.col)
        sk = SKIN.get(s.get("skin", "warm"), s.get("skin", "warm")); fig = s.get("face"); f.set = {None: "toongirl" if f.girl else "toon", "girl": "toongirl", "boy": "toon"}.get(fig, "girl" if fig == "small" and f.girl else "boy" if fig == "small" else fig); f.P = {}
        def cloth(v, std):
            v = v or std
            if v.startswith("#"): return None, v
            return next((p for p in (v, f"clothes/{v}.png") if os.path.exists(p) or os.path.exists(os.path.join(AS, p)) or os.path.exists(os.path.join("art", p))), f"clothes/{v}.png"), None
        si, sc = cloth(s.get("shirt"), "sweater_pink" if f.girl else "tee_red"); pi_, pc = cloth(s.get("pants"), "jeans_dark" if f.girl else "jeans"); top = material(sc, rough=.8) if sc else material(img=si, skin=sk, rough=.8); bot = material(pc, rough=.8) if pc else material(img=pi_, skin=sk, rough=.8); haut = material(sk, rough=.55)
        def neu(k, me, ma, sh=True): o = add(f"{n}_{k}", me, ma, None, sh); o["who"] = n; f.P[k] = o; return o
        neu("T", limb("T", 2, 2, 1, TORSO, waist if f.girl else None), top); neu("RA", limb("RA", 1, 2, 1, RLIMB), top); neu("LA", limb("LA", 1, 2, 1, LLIMB), top); neu("RL", limb("RL", .99, 2, .99, RLIMB), bot); neu("LL", limb("LL", .99, 2, .99, LLIMB), bot)
        if sc:      # plain colour: hands stay skin
            for k in ("RA", "LA"): neu(k + "h", limb("Hand", 1.012, .42, 1.012, None), haut); f.P[k + "h"]["on"] = k
        if pc:
            for k in ("RL", "LL"): neu(k + "h", limb("Shoe", 1.02, .42, 1.06, None), material(s.get("shoes", "#2d2a35"), rough=.6)); f.P[k + "h"]["on"] = k
        neu("H", limb("H", 1.25, 1.25, 1.25, None, None, .5, .2), haut); h = s.get("hair", "long" if f.girl else "messy")
        if h: neu("hair", hair_mesh(h if h in ("messy", "short", "bob", "long", "ponytail", "twin", "soft") else "messy"), material(HAIRC.get(s.get("haircolor", "brown"), s.get("haircolor", "brown")), rough=.5))
        f.wear = []
        for w in s.get("wear", []):      # own models on the head: dict(model="Hat", at=(x,y,front), s=1, turn=0)
            w = dict(model=w) if isinstance(w, str) else w; a = w.get("at", (0, .62, 0)); q = put(w["model"], (0, 0, 0), tint=w.get("tint")); [o.__setitem__("who", n) for o, _ in q.parts]; f.wear.append((q, at((a[0], a[1], -a[2]), (0, 180 + w.get("turn", 0), 0), w.get("s", 1))))
        f.faces = {}; f.B = {}; HOME = None
    def face(f, k):
        """one plate per expression, only the wanted one is visible"""
        p = f"faces/{f.set}_{k}.png"
        if not os.path.exists(os.path.join(AS, p)):
            b, _, m = k.partition("_"); alt = [f"{f.set}_{x}" for x in ((m,) if m in ("talk1", "talk2", "blink") else ()) + (dict(shock="wow", scared="worried", confused="brow", bored="side", cry="sad", disgust="angry", proud="smirk", rage="angry", wink="smirk").get(b, "calm"), "calm")]; p = next((f"faces/{x}.png" for x in alt if os.path.exists(os.path.join(AS, f"faces/{x}.png"))), None)
        if not p: raise ValueError(f"no face '{k}' in the set '{f.set}'")
        if p not in f.faces:
            if "face" not in PRIM:
                n = 28; g = 1.42; V = []      # a thin skin right on the head: it bends round the corners and never hovers
                from mathutils.bvhtree import BVHTree; h = BVHTree.FromPolygons([v.co for v in f.P["H"].data.vertices], [tuple(q.vertices) for q in f.P["H"].data.polygons])
                for j in range(n + 1):
                    for i in range(n + 1): x, y = g * (i / n - .5), g * (j / n - .5) - .02; hit = h.ray_cast(Vector((clamp(x, -.6, .6), 3, clamp(y, -.6, .6))), Vector((0, -1, 0)))[0]; V.append((x, y, -(hit.y if hit else .3) - .012))
                m = mesh_from("Face", V, [(k + 1, k, k + n + 1, k + n + 2) for j in range(n) for i in range(n) for k in [j * (n + 1) + i]]); u = m.uv_layers.new()
                for l in m.loops: i = l.vertex_index; u.data[l.index].uv = (1 - (i % (n + 1)) / n, i // (n + 1) / n)
                PRIM["face"] = m
            o = add(f"{f.n}_face", PRIM["face"], material(img=p, rough=.6), None, False, f.col); o["who"] = f.n; f.faces[p] = o
        for q, o in f.faces.items(): vis(o, f.on and q == p)
    def show(f, on):
        f.on = on; [vis(o, on) for o in f.P.values()]; [q.show(on) for q, _ in f.wear]
        if not on: [vis(o, False) for o in f.faces.values()]
    def pose(f, wo, p, o):
        """wo = where the person stands (front = -z of it), p = joint angles in degrees, o = options"""
        g = lambda k: list(p.get(k) or (0, 0, 0)); S = scl(f.sc); W, ro = g("waist"), g("root"); ro = (ro[0] + W[0] * .6, ro[1] + W[1] * .5, ro[2] + W[2] * .6); R = mov(0, 3, 0) @ ang(*ro); B = dict(T=R); B["H"] = R @ mov(0, 1, 0) @ ang(*g("neck")) @ mov(0, .5, 0)
        for k, a, b, sx in (("RA", "rs", "re", 1), ("LA", "ls", "le", -1)): q = g(a); q[0] += g(b)[0] * .55; J = R @ mov(sx, .5, 0); B[k] = J @ ang(*q) @ mov(sx * .5, -.5, 0); B[k] = f.grab(p, k, sx, B, J, B[k], o)
        for k, a, b, sx in (("RL", "rh", "rk", 1), ("LL", "lh", "lk", -1)): q = g(a); q[0] += g(b)[0] * .35 - W[0] * .6; q[1] -= W[1] * .5; q[2] -= W[2] * .6; B[k] = R @ mov(sx, -1, 0) @ ang(*q) @ mov(-sx * .5, -1, 0)
        if o.get("lie"): dy = Matrix.Translation((0, o["lie"] / f.sc, 0)) @ Rx(90) @ R.inverted()
        else:
            if o.get("sit"): y = o["sit"] / f.sc + 1.42 - B["T"].translation.y
            else: y = -min((B[k] @ Vector((x, y, z))).y for k, w in ((("RL", .5), ("LL", .5)) if not o.get("floor") else (("RL", .5), ("LL", .5), ("T", 1), ("RA", .5), ("LA", .5))) for x in (-w, w) for y in (-1, 1) for z in (-.5, .5)) + .02 + o.get("up", 0) / f.sc
            dy = mov(0, y, 0)
        G = wo @ S @ dy
        if o.get("touch"):
            z, u, h = o["touch"]; s = 1 if h == "R" else -1; k = h + "A"; J = R @ mov(s, .5, 0); d = (G @ J).inverted() @ z; v = Vector((s * .5, -1.5, 0)); b = ((G @ R).inverted() @ z).normalized().z; u *= 1 - clamp((b - .1) / .4); B[k] = J @ (J.inverted() @ B[k]).to_quaternion().slerp(v.rotation_difference(d), u).to_matrix().to_4x4() @ mov(s * .5, -.5, 0)
        f.B = {k: G @ m for k, m in B.items()}
        for k, ob in f.P.items(): b = f.B["H"] if k == "hair" else f.B[k] if k in B else f.B[ob["on"]] @ mov(0, -.80, 0); setm(ob, b)
        [setm(ob, f.B["H"]) for ob in f.faces.values()]; [q.move(f.B["H"] @ m) for q, m in f.wear]
    def grab(f, p, k, s, B, J, M, o):
        """arm finds its own way to a point on the chest or head"""
        n = "ir" if s > 0 else "il"; w = (p.get(n + "w") or (0, 0))
        if w[0] < .002: return M
        x, y, z = (p[n][0] / w[0], p[n][1] / w[0], p[n][2] / w[0]); h = w[1] / w[0]
        if o.get("grip"): x = s * (min(o["grip"], 2.6) / 2 + .04)
        Z = (B["T"] @ Vector((x, y, -.5 - z))).lerp(B["H"] @ Vector((x * .625, y * .625, -.625 - z)), h); j = J.translation; v0 = Vector((s * .5, -1.5, 0)); d = J.to_3x3().inverted() @ (Z - j); q = v0.rotation_difference(d); r = (J.inverted() @ M).to_quaternion(); return J @ r.slerp(q, w[0]).to_matrix().to_4x4() @ mov(s * .5, -.5, 0)
    def hand(f, side="R"): return f.B[side + "A"] @ mov(0, -1, 0)
# ---------------------------------------------------------------- actions (angles in degrees: x+ = forward/up, z+ = out to the right). Own ones: ACT["salute"] = function(t, k) -> joints, options
def w_(t, f, p=0.): return sin(6.28318 * f * t + p)
def base(t, k):
    s = k.get("seed", 0); w = w_; return dict(root=[0, 0, w(t, .11, s) * .8], waist=[w(t, .23, s), w(t, .09, s) * 2.2, 0], neck=[w(t, .17, s + 1) * 1.6, w(t, .07, s * 2) * 3, w(t, .13, s) * 1.4], rs=[4 + w(t, .23, s) * 1.8, 0, 6 + w(t, .19, s) * 1.2], ls=[2 - w(t, .23, s) * 1.8, 0, -6 - w(t, .21, s) * 1.2], re=[14, 0, 0], le=[12, 0, 0], rh=[0, 0, 1.6], lh=[0, 0, -1.6], rk=[0, 0, 0], lk=[0, 0, 0])
def grab(p, s, z, head=False, u=1.):
    """hand to a point: s 1 right / -1 left, z = (x,y in half body widths and heights, distance in front), head=True: measured on the head"""
    n = "ir" if s > 0 else "il"; p[n] = [z[0] * u, z[1] * u, z[2] * u]; p[n + "w"] = [u, u if head else 0, 0]
ACT = {}
def act(f): ACT[f.__name__.strip("_")] = f; return f
@act
def idle(t, k): return base(t, k), {}
@act
def talk(t, k):
    w = w_; p = base(t, k); s = k.get("seed", 0); a = .35 + .65 * k.get("talk", 0); g = (.5 + .5 * w(t, .62, s)) * a; h = (.5 + .5 * w(t, .47, s + 2)) * a; n = p["neck"]
    p.update(rs=[16 + 44 * g, 14 * g, 8 + 6 * g], re=[34 + 40 * g, 0, 0], ls=[8 + 22 * h, -8 * h, -8 - 5 * h], le=[26 + 30 * h, 0, 0], neck=[n[0] + w(t, 1.15, s) * 3.2 * a, n[1] + w(t, .33, s) * 5 * a, w(t, .41, s) * 3.4 * a], waist=[2 * a, w(t, .31, s) * 5 * a, 0]); return p, {}
@act
def walk(t, k):
    v = k.get("speed", 8); f = v / k.get("sc", 1) / 8.6; s, c = w_(t, f), cos(6.28318 * f * t); a = min(1.15, .55 + v / 18); return dict(root=[-2 - v * .25, s * 3, 0], waist=[0, -s * 5, 0], neck=[2, -s * 2, 0], rs=[-s * 34 * a, 0, 4], ls=[s * 34 * a, 0, -4], re=[16 + max(0, -s) * 22, 0, 0], le=[16 + max(0, s) * 22, 0, 0], rh=[s * 34 * a, 0, 0], lh=[-s * 34 * a, 0, 0], rk=[-max(0, c) * 38 * a - 4, 0, 0], lk=[-max(0, -c) * 38 * a - 4, 0, 0]), dict(up=abs(c) * .07)
@act
def run(t, k):
    v = k.get("speed", 20); f = v / k.get("sc", 1) / 12.5; s, c = w_(t, f), cos(6.28318 * f * t); return dict(root=[-11, s * 4, 0], waist=[-4, -s * 8, 0], neck=[9, -s * 2, 0], rs=[-s * 62, 0, 8], ls=[s * 62, 0, -8], re=[78, 0, 0], le=[78, 0, 0], rh=[s * 56, 0, 0], lh=[-s * 56, 0, 0], rk=[-max(0, c) * 78 - 8, 0, 0], lk=[-max(0, -c) * 78 - 8, 0, 0]), dict(up=abs(c) * .2)
@act
def sneak(t, k): p, o = walk(t, k); p.update(root=[-16, 0, 0], waist=[-9, 0, 0], neck=[20, w_(t, .3) * 22, 0], rs=[56, 10, 6], ls=[56, -10, -6], re=[70, 0, 0], le=[70, 0, 0]); return p, o
@act
def point(t, k): p = base(t, k); u = spring(0, t, 9, 14); p.update(rs=[88 * u + w_(t, .9) * 1.5, 0, 3], re=[2, 0, 0], waist=[0, 7 * u, 0], neck=[0, -4 * u, 0], ls=[-6, 0, -10]); return p, {}
@act
def wave(t, k): p = base(t, k); u = spring(0, t, 9, 14); p.update(rs=[0, 0, 150 * u + w_(t, 1.7) * 13], re=[0, 0, 0]); p["neck"][2] = 5; return p, {}
@act
def hold(t, k): p = base(t, k); p.update(rs=[62, -12, 4], re=[26, 0, 0], ls=[62, 12, -4], le=[26, 0, 0]); y = -.25 + w_(t, .23) * .03; grab(p, 1, (.5, y, 1.1)); grab(p, -1, (-.5, y, 1.1)); return p, dict(grip=k.get("grip", 1))
@act
def phone(t, k): p = base(t, k); p.update(rs=[52, -20, 4], re=[62, 0, 0], neck=[-15 + w_(t, .17) * 1.5, -3, 2], ls=[2, 0, -7]); grab(p, 1, (.45, -.05 + w_(t, .23) * .03, 1.15)); return p, {}
@act
def think(t, k): p = base(t, k); p.update(rs=[84, -26, 2], ls=[42, 20, -4], le=[74, 0, 40], neck=[5, 9, 5 + w_(t, .2) * 2]); grab(p, 1, (.1, -.95, .35), True); grab(p, -1, (.15, -.35, .5)); return p, {}
@act
def armscrossed(t, k): p = base(t, k); p.update(rs=[52, -34, 2], ls=[46, 34, -2], waist=[2, 0, 0]); grab(p, 1, (-.35, -.05, .62)); grab(p, -1, (.35, -.3, .62)); return p, {}
@act
def handsonhips(t, k): p = base(t, k); p.update(rs=[-10, -20, 40], ls=[-10, 20, -40], waist=[3, 0, 0]); [grab(p, s, (s * 1.9, -.75, -.3)) for s in (-1, 1)]; return p, {}
@act
def cheer(t, k): p = base(t, k); s = abs(w_(t, 1.25)); p.update(rs=[150 + s * 16, 0, 20], ls=[150 + s * 16, 0, -20], neck=[12, 0, 0], rk=[-(1 - s) * 26, 0, 0], lk=[-(1 - s) * 26, 0, 0], rh=[(1 - s) * 15, 0, 2], lh=[(1 - s) * 15, 0, -2]); return p, dict(up=s * .9)
@act
def jump(t, k): u = min(t / .62, 1); y = 4 * u * (1 - u); p = base(t, k); p.update(rs=[y * 120, 0, 16], ls=[y * 120, 0, -16], rh=[y * 22, 0, 0], lh=[-y * 12, 0, 0], rk=[-y * 44, 0, 0], lk=[-y * 30, 0, 0]); return p, dict(up=y * k.get("high", 2.6))
@act
def shock(t, k): p = base(t, k); u = spring(0, t, 10, 20); z = w_(t, 11) * 1.2 * math.exp(-t * 3); p.update(root=[9 * u, 0, z], neck=[-4 * u, 0, z * 2], rs=[66 * u, 0, 22 * u], ls=[66 * u, 0, -22 * u], re=[76 * u, 0, 0], le=[76 * u, 0, 0], rh=[-8 * u, 0, 3], lh=[6 * u, 0, -3]); return p, {}
@act
def facepalm(t, k): p = base(t, k); u = ease(0, .35, t); p.update(rs=[112 * u, -26 * u, 0], neck=[-20 * u, 0, 0], waist=[-5 * u, 0, 0]); grab(p, 1, (-.1, .35, .5), True, u); return p, {}
@act
def shrug(t, k): p = base(t, k); u = spring(0, t, 8, 12); p.update(rs=[30 * u, -30 * u, 26 * u], ls=[30 * u, 30 * u, -26 * u], re=[64 * u, 0, 0], le=[64 * u, 0, 0], neck=[3, 0, 9 * u]); return p, {}
@act
def sad(t, k): p = base(t, k); p.update(neck=[-24 + w_(t, .12) * 2, 0, 0], waist=[-9, 0, 0], rs=[7, 0, 2], ls=[7, 0, -2]); return p, {}
@act
def fall(t, k):
    p = base(0, k); u = min(1, (t / .55) ** 2.2); b = math.exp(-(t - .55) * 9) * sin((t - .55) * 24) * 5 if t > .55 else 0; d = 1 if k.get("back") else -1; p.update(root=[d * (88 * u - abs(b)), 0, 0], rs=[u * 150, 0, 30 * u], ls=[u * 150, 0, -30 * u], re=[0, 0, 0], le=[0, 0, 0], rh=[d * -10 * (1 - u) * u * 4, 0, 4], lh=[d * 8 * (1 - u) * u * 4, 0, -6], neck=[d * -14 * u, 18 * u, 0]); return p, dict(floor=True)
@act
def sit(t, k): p = base(t, k); p.update(rh=[86, 0, 5], lh=[86, 0, -5], rk=[0, 0, 0], lk=[0, 0, 0], rs=[26, 0, 3], ls=[26, 0, -3], re=[34, 0, 0], le=[34, 0, 0]); return p, dict(sit=k.get("seat") or 2.)
@act
def sitfloor(t, k): p = base(t, k); p.update(root=[6, 0, 0], rh=[92, 0, 12], lh=[92, 0, -12], rs=[-26, 0, 14], ls=[-26, 0, -14], re=[0, 0, 0], le=[0, 0, 0]); return p, dict(floor=True)
@act
def sleep(t, k): p = base(0, k); p.update(rs=[0, 0, 6], ls=[0, 0, -6], neck=[0, 16, 0], waist=[w_(t, .22) * 1.4, 0, 0]); return p, dict(lie=k.get("seat") or 3.2)
@act
def laugh(t, k): p = base(t, k); s = abs(w_(t, 2.3)); p.update(root=[3, 0, 0], neck=[12 + s * 6, 0, w_(t, .5) * 5], waist=[4 - s * 5, 0, 0], rs=[44, -34, 2], ls=[16 + s * 6, 0, -10]); grab(p, 1, (.1, -.4, .55)); return p, dict(up=s * .05)
@act
def work(t, k): p = base(t, k); s = w_(t, k.get("rate") or 1.4); p.update(waist=[-9, s * 5, 0], neck=[-13, -s * 3, 0], rs=[48 + s * 17, 10, 4], re=[36 - s * 15, 0, 0], ls=[46 - s * 8, -10, -4], le=[34 + s * 6, 0, 0]); return p, {}
@act
def reach(t, k): p = base(t, k); u = ease(0, .4, t); p.update(rs=[104 * u, 0, 2], re=[8, 0, 0], waist=[-6 * u, 8 * u, 0], neck=[6 * u, 0, 0]); return p, {}
@act
def raisehand(t, k): p, o = sit(t, k) if k.get("seat") else (base(t, k), {}); u = spring(0, t, 9, 14); p.update(rs=[174 * u + w_(t, .8) * 2, 0, 4], re=[0, 0, 0]); p["neck"][2] = -4 * u; return p, o
@act
def dance(t, k): s, c = w_(t, 1.05), w_(t, 2.1); p = base(t, k); p.update(root=[0, s * 14, s * 6], waist=[0, -s * 20, 0], neck=[c * 5, 0, -s * 8], rs=[70 + s * 50, 0, 18], ls=[70 - s * 50, 0, -18], re=[70, 0, 0], le=[70, 0, 0], rk=[-max(0, s) * 30, 0, 0], lk=[-max(0, -s) * 30, 0, 0], rh=[max(0, s) * 18, 0, 4], lh=[max(0, -s) * 18, 0, -4]); return p, dict(up=abs(s) * .14)
# ---------------------------------------------------------------- positions of people
def face_dir(M): return (M.to_3x3() @ Vector((0, 0, -1)))
def flat(v): return Vector((v.x, 0, v.z))
def where(P, p, t=0.):
    """spot name | (x, z) | (x, z, face) | (x, z, face, y) | dict(near=, dx=, dz=, face=) | function(t)   ->   matrix"""
    if p is None: return None
    if callable(p): return where(P, p(t), t)
    if isinstance(p, Matrix): return p
    if isinstance(p, str):
        if p not in P.spots: raise ValueError(f"place '{P.key}' has no spot '{p}'. Spots: {', '.join(P.spots)}")
        return where(P, P.spots[p], t)
    if isinstance(p, dict): b = where(P, p["near"], t); q = b.translation + Vector((p.get("dx", 0), 0, p.get("dz", 0))); return mov(q) @ (Ry(180 + p["face"]) if "face" in p else b.to_quaternion().to_matrix().to_4x4())
    x, z = p[0], p[1]; f = p[2] if len(p) > 2 and p[2] is not None else 0; y = p[3] if len(p) > 3 else P.ground(x, z) if P.ground else 0; return mov(x, y, z) @ Ry(180 + f)
def toward(M, v): v = flat(v); return M if v.length < .01 else mov(M.translation) @ Ry(math.degrees(math.atan2(-v.x, -v.z)))
def rlerp(A, B, u): return mov(A.translation.lerp(B.translation, u)) @ A.to_quaternion().slerp(B.to_quaternion(), u).to_matrix().to_4x4()
def keys(P, W, a, n):
    W = [W] if isinstance(W, dict) else list(W); L = []; last = {}; pos = None
    for i, k in enumerate(W):
        q = {x: y for x, y in last.items() if x not in ("to", "by", "speed", "start")} | k; last = q; z = types.SimpleNamespace(**{x: None for x in "pos to by speed act arms face look turn hold seat back high rate joints blink touch".split()}); z.__dict__.update(q)
        z.t = a if i == 0 or k.get("at") is None else T(k["at"]); z.fn = q["pos"] if callable(q.get("pos")) and ("pos" in k or "to" not in k) else None; z.p = where(P, z.fn or k.get("pos"), z.t) or pos or where(P, next(iter(P.spots), None) or (0, 0)); pos = z.p; z.q = None; z.lift = False
        if k.get("to") is not None:
            z.q = where(P, k["to"], z.t); d = z.q.translation - z.p.translation; l = flat(d).length; z.lift = l < .3 and abs(d.y) > .05; l = abs(d.y) if z.lift else l; v = k.get("speed") or (4 if z.lift else dict(run=20, sneak=5).get(k.get("act"), 9)); z.len = max(.2, T(k["by"]) - z.t) if k.get("by") else l / v; z.speed = l / max(.01, z.len); pos = z.q
            if l < .3 and not z.lift: z.q = None
        if (z.act or "idle") not in ACT: raise ValueError(f"unknown action '{z.act}' for {n}. Actions: {', '.join(sorted(ACT))}")
        if z.hold: h = dict(model=z.hold) if isinstance(z.hold, str) else dict(z.hold); z.hopt = h; z.hid = n + json.dumps(h, default=str)
        else: z.hopt = z.hid = None
        L.append(z)
    return sorted(L, key=lambda z: z.t)
def stand(S, k, t):
    if k.fn: return where(S.P, k.fn, t), False
    if k.q is None: return k.p, False
    u = (t - k.t) / k.len; d = k.q.translation - k.p.translation
    if k.lift: return rlerp(k.p, k.q, ease(0, 1, u)), False
    if u >= 1: return rlerp(mov(k.q.translation) @ toward(k.p, d).to_quaternion().to_matrix().to_4x4(), k.q, ease(0, .3, t - k.t - k.len)), False
    x = k.p.translation.lerp(k.q.translation, max(0, u))
    if S.P.ground: x.y = S.P.ground(x.x, x.z)
    return rlerp(mov(x) @ k.p.to_quaternion().to_matrix().to_4x4(), mov(x) @ toward(k.p, d).to_quaternion().to_matrix().to_4x4(), ease(0, .22, t - k.t)), True
def state(S, n, t):
    L = S.keys[n]; i = max([j for j, k in enumerate(L) if t >= k.t] or [0]); k = L[i]; M, go = stand(S, k, t)
    o = L[i - 1] if i else None
    if o and k.q is None and not k.fn and not o.fn and t - k.t < .35:
        a = o.q or o.p
        if (a.translation - k.p.translation).length < .2: M = rlerp(a, M, ease(0, .35, t - k.t))      # turns round on the spot
    if k.turn:
        f = S.campos if k.turn == "camera" else stand(S, S.keys[k.turn][0], t)[0].translation if k.turn in S.keys else None
        if f is not None: M = rlerp(M, toward(M, f - M.translation), ease(0, .35, t - k.t))
    return k, M, go, L[i - 1] if i else None
def head_at(k, M, t):
    a = k.act
    if a == "sit" or a == "raisehand" and k.seat: return Vector((0, (k.seat or 2) + 2.95, 0))
    if a == "sleep": return Vector((0, (k.seat or 3.2) + .6, 0))
    if a == "sitfloor": return Vector((0, 2.6, 0))
    if a == "fall" and t > k.t + .35: return face_dir(M) * (-2.2 if k.back else 2.2) + Vector((0, 1, 0))
    return Vector((0, 4.5, 0))
# ---------------------------------------------------------------- camera: size of the picture (height in studs), height of the look
GR = dict(extreme=(1.9, 4.55), close=(3.1, 4.35), medium=(4.9, 3.95), full=(7.6, 3.1), wide=(14, 4.4), epic=(30, 8)); MOVES = {}
def subjects(S): on = S.cam.get("on") or S.default; return on if isinstance(on, list) or isinstance(on, tuple) and isinstance(on[0], str) else [on]
def vec(S, x, t, head=4.3):
    if callable(x): x = x(t)
    if isinstance(x, bpy.types.Object): return (KI @ x.matrix_world.translation.to_4d()).to_3d()
    if isinstance(x, Thing): return x.M.translation.copy()
    if isinstance(x, str):
        if x.startswith("obj:"):
            if x[4:] not in bpy.data.objects: raise ValueError(f"camera looks at object '{x[4:]}' which is not in the file")
            return vec(S, bpy.data.objects[x[4:]], t)
        if x in S.keys: k, M, _, _ = state(S, x, t); return M.translation + head_at(k, M, t) * PEOPLE[x].sc
        if x in S.P.spots: return where(S.P, x, t).translation + Vector((0, head * .7, 0))
        raise ValueError(f"camera looks at '{x}' who is not in this shot")
    return Vector(x)
def camera(S, t, dw=0., dd=1.):
    """-> position, look point, lens angle, distance, roll"""
    c = S.cam; u = clamp((t - S.a) / max(.1, S.b - S.a)); asp = 16 / 9 if FILM["format"] == "16:9" else 9 / 16; fov = c.get("fov") or (46 if asp < 1 else 34); roll = c.get("roll", 0.); wt = S.tw(t) if getattr(S, "tw", None) else t
    if callable(c.get("fly")): r = list(c["fly"](t, S)) + [None, None]; p, l = vec(S, r[0], wt), vec(S, r[1] or S.default, wt); return p, l, r[2] or fov, (l - p).length, r[3] or 0.
    if c.get("fly"):
        L = c["fly"]; n = len(L); X = [T(q["at"]) if q.get("at") is not None else S.a + (S.b - S.a) * i / max(1, n - 1) for i, q in enumerate(L)]; i = 0
        while i < n - 2 and t > X[i + 1]: i += 1
        w = clamp((t - X[i]) / max(.01, X[i + 1] - X[i])) if n > 1 else 0; look = []; la = None
        for q in L: la = q.get("look") or la or c.get("on") or S.default; look.append(la)
        def curve(g):      # one smooth line through all points, no jerk where two pieces meet
            G = [g(j) for j in range(n)]
            if n == 1: return G[0]
            def m(j): return G[0] * 0 if j <= 0 and not L[j].get("fast") or j >= n - 1 and not L[j].get("fast") or L[j].get("stop") else (G[min(n - 1, j + 1)] - G[max(0, j - 1)]) * (1 / (X[min(n - 1, j + 1)] - X[max(0, j - 1)]))
            h = X[i + 1] - X[i]; return G[i] * (2 * w ** 3 - 3 * w * w + 1) + m(i) * (h * (w ** 3 - 2 * w * w + w)) + G[i + 1] * (3 * w * w - 2 * w ** 3) + m(i + 1) * (h * (w ** 3 - w * w))
        p, l = curve(lambda j: vec(S, L[j]["pos"], wt)), curve(lambda j: vec(S, look[j], wt)); return p, l, curve(lambda j: float(L[j].get("fov") or fov)), (l - p).length, curve(lambda j: float(L[j].get("roll", 0)))
    if c.get("frm") is not None: e = u if c.get("linear") else ease(0, 1, u); p = vec(S, c["frm"], wt).lerp(vec(S, c.get("to") or c["frm"], wt), e); lk = c.get("look") or c.get("on") or S.default; l = vec(S, lk, wt).lerp(vec(S, c.get("look2") or lk, wt), e); return p, l, fov, (l - p).length, roll
    on = subjects(S); size = c.get("size", "medium")
    if size not in GR: raise ValueError(f"unknown camera size '{size}' ({', '.join(GR)})")
    G = GR[size]; mv = c.get("move") or "push"; tf = wt if mv in ("follow", "chase") or S.walks and mv != "static" else S.a + .001; m, look, sc, low, xs = Vector(), Vector(), 0, 0, []
    for k in on:
        if isinstance(k, str) and k in S.keys:
            kk, M, _, _ = state(S, k, tf); h = head_at(kk, M, tf); up = (kk.seat or 2) - 1.5 if kk.act == "sit" or kk.act == "raisehand" and kk.seat else (h.y - 4.2) * .8 if h.y < 4 else 0; low = 2.6 if h.y < 2 else low; look += face_dir(state(S, k, (S.a + S.b) / 2)[1]); m += M.translation + Vector((0, up, 0)); sc = max(sc, PEOPLE[k].sc); xs.append(M.translation)
        else: m += vec(S, k, tf) - (Vector((0, G[1], 0)) if size not in ("wide", "epic") else Vector()); sc = max(sc, 1)
    n = len(on); m /= n
    if look.length < .2: d = xs[1] - xs[0] if len(xs) > 1 else Vector((1, 0, 0)); look = Vector((-d.z, 0, d.x)); look = -look if look.z < 0 else look
    look = flat(look).normalized(); w = c.get("angle", 18) + dw; amt = c.get("amount", 1.)
    if mv == "orbit": w += (u - .5) * amt * 26
    di = (Ry(w).to_3x3() @ look); right = di.cross(Vector((0, 1, 0))); sp = max([abs((a - b).dot(right)) for a in xs for b in xs] or [0]); hh = G[0] * (1.32 if asp < 1 else 1) / c.get("zoom", 1); hh *= sc if size not in ("wide", "epic") else 1; hh = max(hh, (sp + (3 if n > 1 else 0)) / asp)
    if mv == "push": hh *= 1 + (.5 - u) * .13 * amt
    if mv == "pull": hh *= 1 + (u - .5) * .22 * amt
    d = hh / 2 / math.tan(rad(fov / 2))
    if dd != 1: d *= dd; fov = min(80, 2 * math.degrees(math.atan(hh / 2 / d)))
    z = m + Vector((0, 3.9 * sc if n > 1 and G[0] < 7 else G[1] * (sc if G[0] < 9 else 1), 0)); z.y -= hh * .035 if asp < 1 else 0; p = z + di * d + Vector((0, c.get("height", 3 if G[0] > 9 else .35) + low, 0))
    if mv == "rise": p.y += (u - .5) * 3 * amt
    elif mv == "slide": p += right * (u - .5) * 2.4 * amt
    elif mv == "tilt": z.y += (u - .5) * 3 * amt
    elif mv in MOVES: return MOVES[mv](S, t, u, p, z, fov, d, roll, amt)      # more moves can be added: function -> position, look, lens, distance, roll
    elif mv not in ("push", "pull", "orbit", "static", "follow"): raise ValueError(f"unknown move '{mv}'. There is: push pull orbit rise slide tilt static follow {' '.join(MOVES)}")
    return p, z, fov, d, roll
def watched(S):
    c = S.cam
    if c.get("fly") and not c.get("on"): return []
    if c.get("frm") is not None and not c.get("on"): return [c["look"]] if isinstance(c.get("look"), str) and c["look"] in S.keys else []
    return [k for k in subjects(S) if isinstance(k, str) and k in S.keys]
def ray(p, d, l, not_who=()):
    """first thing on this line: name or None"""
    dg = bpy.context.evaluated_depsgraph_get(); a = (K @ p.to_4d()).to_3d(); v = (K.to_3x3() @ d).normalized()
    for _ in range(12):
        ok, q, _, _, o, _ = bpy.context.scene.ray_cast(dg, a, v, distance=max(.01, l))
        if not ok: return None
        if (o.get("who") in not_who and o.get("who")) or o.name.startswith("Sky"): g = (q - a).length + .02; l -= g; a = q + v * .02; continue
        return o.get("who") or o.name
def judge(S, cams):
    """how many things are in the way, for every camera in cams = [(turn, distance)]"""
    X = [0] * len(cams); WER = [None] * len(cams)
    for u in (.04, .5, .96):
        t = mix(S.a, S.b, u); world(S, t); bpy.context.view_layer.update()
        for i, (dw, dd) in enumerate(cams):
            if S.stop is not None and i > S.stop: break
            p, z, fov, _, _ = camera(S, t, dw, dd); w = []
            if p.y < (S.P.ground(p.x, p.z) if S.P.ground else 0) + .5: w += ["the ground"]
            for k in watched(S):
                f = PEOPLE[k]; h = f.B["H"].translation; side = (h - p).normalized().cross(Vector((0, 1, 0))) * .5 * f.sc
                for o in (Vector((0, .35, 0)), Vector((0, -.45, 0)), side, -side): d = h + o - p; w += [r for r in [ray(p, d, d.length - .75, (k, S.cam.get("over")))] if r]
            b = S.P.box
            if b and S.cam.get("frm") is None and not S.cam.get("fly") and not (b[0] < p.x < b[1] and b[2] < p.z < b[3]): w += ["a wall"] * 2
            f_, n_ = (z - p).normalized(), min(.8, .15 * (z - p).length); h_ = math.tan(rad(fov / 2)) * .7; b_ = h_ * (16 / 9 if FILM["format"] == "16:9" else 9 / 16); nah = [r for d in (f_, f_ + side_of(f_) * b_, f_ - side_of(f_) * b_) for r in [ray(p, d, n_, ())] if r]; X[i] += len(w) + 2 * len(nah); WER[i] = WER[i] or next(iter(w + nah), None)
    return X, WER
def side_of(d): return d.cross(Vector((0, 1, 0)))
# ---------------------------------------------------------------- load + check
PEOPLE, PLACES = {}, {}      # name -> Person, name -> place: usable in live and fx, e.g. PEOPLE["max"].hand("R").translation
class NS(types.SimpleNamespace): pass
KNOWN = dict(film="format music cast places tail shots sounds captions fx filter glow samples exposure view offscreen", shot="at place who cam trans sounds props fx light caption_y filter key live insert ramp focus", cam="size on angle height move amount zoom roll fov dof shaky steady fly frm to look look2 linear lock over keep ok",
    who="at pos to by speed act arms face look turn hold seat back high rate joints blink touch", cast="type shirt pants shoes hair haircolor skin face scale wear", prop="model at till s tint drop to len turn from pos text image pop h w")
def known(art, d):
    f = [k for k in d if k not in KNOWN[art].split()]
    if f: WARN.append(f"{art}: unknown option {', '.join(map(repr, f))}, it does nothing. Possible: {KNOWN[art]}")
def build(k, v):
    global HOME; v = v if isinstance(v, (tuple, list)) else (v, "own" if BASE else "day"); P = NS(key=k, light=v[1] if len(v) > 1 else "day", sound=v[2] if len(v) > 2 else "outside", ground=None, live=None, box=None, tnow=None, indoor=False); P.col = HOME = bpy.data.collections.new("Place_" + k); bpy.context.scene.collection.children.link(P.col); P.spots = v[0](P) or {}; P.indoor = P.indoor or bool(P.box); HOME = None; P.obs = list(P.col.all_objects); return P
def held(h):
    n = h["model"]
    if n in PROPS: return PROPS[n](h)
    if n == "Phone": b = board(.62, 1.16, back="#22242f", thick=.09); c = board(.55, 1.06, text=h.get("text"), img=h.get("image"), back="#2a62c4", color="#ffffff", glow=1.); b.parts += [(o, mov(0, 0, .045) @ m) for o, m in c.parts]; return b
    if n == "Note": return board(h.get("w", 1.1), h.get("h", 1.4), text=h.get("text"), img=h.get("image"), thick=.04, back=h.get("tint", "#fff6d6"))
    return put(n, tint=h.get("tint"))
PROPS = {}
def load(film, plan):
    global PLAN, FILM, SH, WARN, HOME; PLAN, FILM, WARN = plan, film, []; film.setdefault("format", "9:16"); SH = []; PEOPLE.clear(); PLACES.clear(); _index(); studio()
    for k, v in film["places"].items(): PLACES[k] = build(k, v)
    known("film", film); [known("cast", s) for s in film.get("cast", {}).values()]; [(known("shot", s), known("cam", s.get("cam") or {}), [known("prop", o) for o in s.get("props", [])], [known("who", k) for w in (s.get("who") or {}).values() for k in ([w] if isinstance(w, dict) else w)]) for s in film["shots"]]
    for n, s in film.get("cast", {}).items(): PEOPLE[n] = Person(n, s)
    Q = film["shots"]; A = [0.] + [T(s["at"]) for s in Q[1:]]; B = A[1:] + [plan["dur"]]; prev = None
    for i, s in enumerate(Q):
        S = NS(i=i + 1, src=s, a=A[i], b=B[i], cam=dict(s.get("cam") or {}), stop=None, campos=None, fxs={}, props=[], hold={}); wo = f"shot {i + 1} ({S.a:.1f} s)"
        if S.b - S.a < .05: raise ValueError(f"{wo} has no length ({S.a:.2f} - {S.b:.2f})")
        try:
            S.place = s.get("place") or (prev.place if prev else next(iter(PLACES)))
            if S.place not in PLACES: raise ValueError(f"unknown place '{S.place}'")
            S.P = P = PLACES[S.place]; S.light = s.get("light") or P.light; light(S.light)
            if "who" in s:
                for n in s["who"]:
                    if n not in PEOPLE: raise ValueError(f"'{n}' is not in the cast")
                S.keys = {n: keys(P, w, S.a, n) for n, w in s["who"].items()}
            else: S.keys = prev.keys if prev and prev.place == S.place else {}
            S.default = next((l["who"] for l in plan["lines"] if l["a"] < S.b - .1 and l["b"] > S.a + .1 and l["who"] in S.keys), next(iter(S.keys), None)) or (0, 3, 0)
            HOME = S.col = bpy.data.collections.new(f"Shot_{i + 1:02d}"); bpy.context.scene.collection.children.link(S.col)
            for o in s.get("props", []): S.props.append(NS(o=o, m=held(o), M=(where(P, o.get("pos")) or Matrix()) @ Ry(180 + o.get("turn", 0)), t=T(o.get("at")) if o.get("at") is not None else S.a))
            for x in S.props:
                if x.o.get("from"): x.M = state(S, x.o["from"], x.t)[1] @ mov(1.15, 0, -1.5) @ Ry(180 + x.o.get("turn", 0)); x.o.setdefault("drop", 2.6)
            for n, L in S.keys.items():
                for k in L:
                    if k.hid and k.hid not in S.hold: S.hold[k.hid] = prev.hold[k.hid] if prev and k.hid in prev.hold else held(k.hopt)
            if s.get("insert"): h = dict(model=s["insert"]) if isinstance(s["insert"], str) else dict(s["insert"]); S.ins = (held(h), h); S.ins[0].show(False)
            HOME = None; c = bpy.data.cameras.new(f"Cam_{i + 1:02d}"); c.clip_start = .1; c.clip_end = 3000; c.sensor_fit = "VERTICAL"; S.ob = bpy.data.objects.new(c.name, c); bpy.context.scene.collection.objects.link(S.ob); S.ob.rotation_mode = "QUATERNION"; S.dw, S.dd = 0, 1; SH.append(S)
            if LOADED_HOOK: LOADED_HOOK(S)
            S.walks = any(k.q is not None and k.t < S.b - .1 and k.t + k.len > S.a + .1 for n in watched(S) for k in S.keys[n]); S.campos = camera(S, S.a + .01)[0]
            fest = bool(S.cam.get("fly") or S.cam.get("frm") is not None); X = [(0, 1)] if fest or S.cam.get("lock") else [(0, 1), (14, 1), (-14, 1), (28, 1), (-28, 1), (0, .75), (45, 1), (-45, 1), (20, .72), (-20, .72), (0, .55), (65, .8), (-65, .8), (35, .55), (-35, .55)]; r, wer = judge(S, X[:1])
            if r[0] and len(X) > 1: r, wer = judge(S, X)
            j = r.index(min(r)); S.dw, S.dd = X[j]; S.bad = 0 if S.cam.get("ok") else r[j]; S.campos = camera(S, S.a + .01, S.dw, S.dd)[0]
            if S.bad: WARN.append(f"{wo}: {wer[j]} is in front of {' + '.join(watched(S)) or 'the lens'}. Other angle, other spot or size=\"close\". Wanted like this? Then ok=True in cam.")
            elif j: WARN.append(f"shot {i + 1}: camera moved by itself (angle {S.dw:+d}, distance x{S.dd}) to see everyone")
            if not fest and abs(S.cam.get("angle", 0)) < 100:
                for n in watched(S):
                    b = 0
                    for u in (.1, .5, .9): t = mix(S.a, S.b, u); M = state(S, n, t)[1]; v = flat(camera(S, t, S.dw, S.dd)[0] - M.translation); b += v.length > .01 and v.normalized().dot(face_dir(M)) < -.3
                    if b >= 2: WARN.append(f"{wo}: {n} is seen from behind. Turn the person or use the other sign of angle.")
        except Exception as e: e.args = (f"{wo}: {e}",); raise
        prev = S
    for l in plan["lines"]:
        if l["who"] in PEOPLE and l["who"] not in film.get("offscreen", []) and not any(S.a < l["b"] and S.b > l["a"] and l["who"] in S.keys for S in SH): WARN.append(f"line {l['n']}: {l['who']} speaks but is in no shot at that time (wanted? then offscreen=[\"{l['who']}\"])")
def describe():
    """film.json: what sound, captions, director and checks need"""
    st, sn, out = [], [[T(x[0]), x[1], x[2] if len(x) > 2 else 1] for x in FILM.get("sounds", [])], []
    for S in SH:
        sn += [[T(x[0]), x[1], x[2] if len(x) > 2 else 1] for x in S.src.get("sounds", [])]
        if "who" in S.src:
            for n, L in S.keys.items():
                for j, k in enumerate(L):
                    if k.q is not None and not k.lift:
                        f = k.speed / PEOPLE[n].sc / (12.5 if k.act == "run" else 8.6); e = min(k.len, L[j + 1].t - k.t if j + 1 < len(L) else 1e9); z = .25 / f
                        while z < e: st.append([k.t + z, "step", S.place]); z += .5 / f
        c = S.cam; tun = sum(bool(k.act and k.act not in ("idle", "talk") or k.q is not None or k.hold) for L in S.keys.values() for k in L) if "who" in S.src else 0; tun += bool(S.src.get("live") or S.P.live)
        out.append(dict(who=list(S.keys), busy=tun, fresh="who" in S.src, on=c["on"] if isinstance(c.get("on"), str) else None, ang=c.get("angle"), fx=bool(S.src.get("fx")), props=len(S.props), mv="fly" if c.get("fly") else ("slide" if c.get("to") else "hold") if c.get("frm") is not None else "hold" if c.get("move") == "static" else c.get("move") or "push", i=S.i, a=S.a, b=S.b, place=S.place, light=S.light if isinstance(S.light, str) else "own", blind=bool(c.get("fly") or c.get("frm") is not None) and not watched(S), trans=S.src.get("trans"), size=c.get("size") or ("free" if c.get("fly") or c.get("frm") is not None else "medium"), bad=S.bad, cap=S.src.get("caption_y"), filter=S.src.get("filter"), indoor=S.P.indoor, kind=S.P.sound))
    m = FILM.get("music") or [(0, "tropic")]; m = [(0, m)] if isinstance(m, str) else m
    return dict(engine="blender", dur=PLAN["dur"], shots=out, sounds=sn, steps=st, warnings=WARN, format=FILM["format"], music=[[T(x[0]), x[1], x[2] if len(x) > 2 else 1] for x in m], captions=FILM.get("captions") or {}, filter=FILM.get("filter"), glow=FILM.get("glow", .5))
# ---------------------------------------------------------------- one moment
def mouth(l, t):
    for w in l["words"]:
        if w["a"] <= t < w["b"]: s = sin(((t - w["a"]) * 7.5 + w["a"] * 3) * pi); return 1., "talk2" if s > .25 else "talk1" if s > -.55 else None
    return .35, None
def pose1(S, n, k, go, t, talk_, seed):
    a = k.act or "idle"
    if k.q is not None: a = ("walk" if a not in ("run", "sneak", "walk") else a) if go else "idle" if a in ("walk", "run", "sneak") else a
    if a == "idle" and talk_ > 0: a = "talk"
    f = PEOPLE[n]; z = t + seed if a in ("idle", "talk", "hold", "sit", "work") else t - k.t; g = S.hold[k.hid].wide * (k.hopt.get("s", 1)) if k.hid else None; K_ = {x: y for x, y in dict(talk=talk_, seed=seed, speed=k.speed, sc=f.sc, grip=g, seat=k.seat, high=k.high, rate=k.rate, back=k.back).items() if y is not None}; r = ACT[a](max(0, z), K_); p, o = r if isinstance(r, tuple) else (r, {})
    ARM = ("rs", "ls", "re", "le", "ir", "il", "irw", "ilw"); extra = k.arms or (k.act if go and k.act not in (None, "walk", "run", "sneak", "idle", "talk") else None)
    if extra: r = ACT[extra](max(0, z), K_); q, oo = r if isinstance(r, tuple) else (r, {}); [p.__setitem__(x, q.get(x)) for x in ARM + (("neck",) if k.arms else ())]; o["grip"] = oo.get("grip")
    if k.joints: p.pop("irw", 0) if k.joints.keys() & {"rs", "re"} else 0; p.pop("ilw", 0) if k.joints.keys() & {"ls", "le"} else 0; p.update(k.joints)
    return p, o
def blend(a, b, e): return {x: [mix(u, v, e) for u, v in zip(a.get(x) or (0, 0, 0), b.get(x) or (0, 0, 0))] for x in {*a, *b}}
def gaze(S, n, t, l):
    if l and l["who"] != n and l["who"] in S.keys: return vec(S, l["who"], t)
    if l and l["who"] == n: q = [vec(S, m, t) for m in S.keys if m != n]; me = vec(S, n, t); return min(q, key=lambda v: (v - me).length) if q else S.campos
def turn_to(M, h, z):
    if z is None: return 0., 0.
    v = M.to_3x3().inverted() @ (z - h); y = math.degrees(math.atan2(-v.x, -v.z)); x = math.degrees(math.atan(v.y / max(.5, math.hypot(v.x, v.z)))); return (0., 0.) if abs(y) > 115 else (clamp(y, -66, 66), clamp(x, -22, 22))
def people(S, t):
    l = next((l for l in PLAN["lines"] if l["a"] - .02 <= t < l["b"] + .02), None)
    for n, f in PEOPLE.items():
        if n not in S.keys: f.show(False); continue
        f.show(True); seed = (len(n) * 1.7 + ord(n[0]) * .37) % 6; k, M, go, old = state(S, n, t); mine = l and l["who"] == n; tk, mu = mouth(l, t) if mine else (0., None); p, o = pose1(S, n, k, go, t, tk, seed)
        if mine and tk > 0 and not k.act: p = blend(base(t + seed, dict(seed=seed)), p, ease(l["a"] - .05, l["a"] + .3, t) * (1 - ease(l["b"] - .1, l["b"] + .02, t)))
        if old and t - k.t < .28: e = ease(0, .28, t - k.t); q, oo = pose1(S, n, old, old.q is not None and t < old.t + old.len, t, tk, seed); p = blend(q, p, e); o["up"] = mix(oo.get("up", 0), o.get("up", 0), e)
        h = M.translation + Vector((0, 4.5 * f.sc, 0)); look = k.look
        if look == "ahead": y1 = x1 = 0.
        elif look: y1, x1 = turn_to(M, h, S.campos if look == "camera" else vec(S, look, t))
        else: V = [q for q in PLAN["lines"] if q["a"] <= t + .12]; a, b = V[-1] if V else None, V[-2] if len(V) > 1 else None; ya, xa = turn_to(M, h, gaze(S, n, t, a)); yb, xb = turn_to(M, h, gaze(S, n, t, b)); e = ease(a["a"] - .12, a["a"] + .35, t) if a else 1; y1, x1 = mix(yb, ya, e), mix(xb, xa, e)
        if S.campos is not None and not S.cam.get("fly") and S.cam.get("frm") is None and look != "ahead" and k.act != "fall":      # never turn the face away from the camera
            v = M.to_3x3().inverted() @ (S.campos - h); yy = math.degrees(math.atan2(-v.x, -v.z)); y1 = clamp(y1, clamp(yy - 40, -66, 66), clamp(yy + 40, -66, 66)) if abs(yy) < 130 else y1
        if not o.get("lie"): dr = .25 if k.act in ("phone", "work", "facepalm", "sad") else 1; ne, wa = p.get("neck") or (0, 0, 0), p.get("waist") or (0, 0, 0); p["neck"] = [ne[0] + x1 * dr * .8, ne[1] + y1 * .68 * dr, ne[2]]; p["waist"] = [wa[0], wa[1] + y1 * .3 * dr, wa[2]]
        g = k.face or "calm"; r = (t + seed * 1.31) % 3.4; g = "blink" if k.act == "sleep" else (mu if g == "calm" else g + "_" + mu) if mu else ("blink" if g == "calm" else g + "_blink") if r < .11 and k.blink is not False and g not in ("laugh", "proud") else g; f.face(g)
        if k.touch: h, z = ("L", k.touch[1]) if isinstance(k.touch, tuple) and k.touch[0] == "L" else ("R", k.touch); o["touch"] = (vec(S, z, t), ease(0, .3, t - k.t), h)
        elif old and old.touch and t - k.t < .28: h, z = ("L", old.touch[1]) if isinstance(old.touch, tuple) and old.touch[0] == "L" else ("R", old.touch); o["touch"] = (vec(S, z, t), 1 - ease(0, .28, t - k.t), h)
        f.pose(M, p, o)
        if k.hid:
            q, H = S.hold[k.hid], k.hopt; q.show(True); s = H.get("s", 1); c = at((0, 0, 0), H.get("turn", (0, 0, 0)), s)
            if k.act == "hold" or k.arms == "hold": a, b = f.hand("R").translation, f.hand("L").translation; q.move(mov((a + b) / 2) @ M.to_quaternion().to_matrix().to_4x4() @ mov(0, H.get("y", .12 if H["model"] == "Note" else -.2), -.35) @ Ry(180) @ c)
            elif H["model"] == "Phone": a = f.hand("R").translation + Vector((0, .45 * f.sc, 0)); v = f.B["H"].translation - a; q.move(mov(a) @ (Vector((0, 0, 1)).rotation_difference(v.normalized())).to_matrix().to_4x4() @ c)
            else: q.move(mov(f.hand("L" if H.get("left") else "R").translation) @ M.to_quaternion().to_matrix().to_4x4() @ mov(0, H.get("y", -.15), -.25) @ Ry(180) @ c)
def world(S, t):
    """everything except the camera"""
    global CUR
    if CUR is not S:
        CUR = S; light(S.light); [vis(o, P is S.P) for P in PLACES.values() for o in P.obs]
        for q in SH + [S]:
            for x in q.props: x.m.show(False)
            for h in q.hold.values(): h.show(False)
            if getattr(q, "ins", None): q.ins[0].show(q is S)
            for o in getattr(q, "fxo", []): vis(o, False)
    else: [h.show(False) for h in S.hold.values()]
    tt = S.tw(t) if getattr(S, "tw", None) else t
    if BASE: g = tt * FPS + 1; bpy.context.scene.frame_set(int(g), subframe=g - int(g))
    if S.P.live: S.P.live(tt)
    people(S, tt)
    for x in S.props:
        o = x.o; on = tt >= x.t and (o.get("till") is None or tt < T(o["till"])); x.m.show(on)
        if on:
            M = x.M.copy()
            if o.get("to") is not None: M = rlerp(M, where(S.P, o["to"]) @ Ry(180 + o.get("turn", 0)), ease(0, 1, (tt - x.t) / o.get("len", 1)))
            if o.get("drop"): M = mov(0, drop(x.t, tt, o["drop"]), 0) @ M
            s = o.get("s", 1) * (max(.02, spring(x.t - .001, tt, 10, 16)) if o.get("at") is not None and not o.get("drop") and o.get("pop", True) else 1); x.m.move(M @ scl(s))
    if S.src.get("fx") or FILM.get("fx"): run_fx(S, tt)
CUR = None; LOADED_HOOK = None
def run_fx(S, t):
    global HOME
    if not hasattr(S, "X"): S.X = NS(pool={}, S=S); S.fxo = []
    HOME = S.col; S.used = set(); [f(t, S.X) for f in (S.src.get("fx"), FILM.get("fx")) if f]; HOME = None; S.fxo = [o for o in S.col.objects if o.name.startswith(("Part", "fx", "Board", "Text", "Pic")) and not any(o is q for x in S.props for q, _ in x.m.parts) and not any(o is q for h in S.hold.values() for q, _ in h.parts)]
    for k, L in S.X.pool.items(): [vis(o, k in S.used) for o in L]
def frame(t):
    """the whole picture of second t"""
    global SHAKE; S = next((q for q in reversed(SH) if t >= q.a - 1e-6), SH[0]); S.campos = camera(S, t, S.dw, S.dd)[0]; world(S, t); p, z, fov, d, roll = camera(S, t, S.dw, S.dd); S.campos = p.copy(); c = S.cam
    hh = 0 if c.get("steady") else c.get("shaky", 1) * .0042 * d; r = lambda a, b: sin(t * a + b) + .6 * sin(t * a * 1.71 + b * 2.3); p = p + Vector((r(1.1, .3), r(.9, 1.7), r(1.3, 4))) * hh * .5; z = z + Vector((r(.8, 2.1), r(1.05, .9), 0)) * hh * .42
    for a, s in SHAKE:
        if 0 <= t - a < .7: e = t - a; q = s * math.exp(-e * 7) * d * .02; z = z + Vector((sin(e * 71) * q, sin(e * 83 + 1) * q, 0))
    o = S.ob; v = K.to_3x3() @ (z - p); o.matrix_basis = Matrix.LocRotScale((K @ p.to_4d()).to_3d(), v.to_track_quat("-Z", "Y"), None) @ Matrix.Rotation(rad(-roll), 4, "Z"); o.data.angle_y = rad(clamp(fov, 3, 130)); bpy.context.scene.camera = o
    if getattr(S, "ins", None):      # one thing big in front of the lens, the world behind goes soft
        q, h = S.ins
        if not hasattr(S, "ih"): q.move(Matrix()); bpy.context.view_layer.update(); Y = np.array([(KI @ (ob.matrix_basis @ Vector(e)).to_4d())[:3] for ob, _ in q.parts for e in ob.bound_box]); S.ih, S.im = float(np.ptp(Y[:, 1])), Vector(((Y.max(0) + Y.min(0)) / 2).tolist())
        g = S.ih / (2 * h.get("fill", .7) * math.tan(rad(fov / 2))); w = Matrix.Translation(p + (z - p).normalized() * g) @ (KI.to_3x3() @ o.matrix_basis.to_3x3()).to_4x4(); up = 1 - spring(S.a, t, 9, 13)
        q.move(w @ mov(0, -up * S.ih * 1.3 + sin(t * 1.3) * .01 * S.ih, 0) @ ang(h.get("tilt", 0), h.get("turn", 0), -2 + sin(t * .9)) @ mov(-S.im)); D_ = g
    else: D_ = None
    m = light(S.light); key = LIT["key"]; size = c.get("size") or ("free" if c.get("fly") or c.get("frm") is not None else "medium"); on = bool(S.keys) and size not in ("wide", "epic")
    if size == "free" and on:      # the light goes to the nearest face in front of the lens
        w = (z - p).normalized(); H = [h for h in (PEOPLE[n].B["H"].translation for n in S.keys) if (h - p).dot(w) > .2]; on = bool(H)
        if H: z = min(H, key=lambda h: (h - p).length); d = (z - p).length
    q = z + (p - z).normalized() * min(7, d * .8) + Vector((1.5, 2.2, 0)); g = K.to_3x3() @ (z - q); key.matrix_basis = Matrix.LocRotScale((K @ q.to_4d()).to_3d(), g.to_track_quat("-Z", "Y"), None); key.data.energy = 420 * m["key"] * S.src.get("key", 1) * (.8 * clamp((19 - d) / 6) if size == "free" else 1) if on else 0; key.data.color = lin("#c4ceff" if m.get("cool") else "#ffecd6")
    D = o.data.dof; b = c.get("dof", dict(extreme=.8, close=.6, medium=.35, full=.15).get(size, 0)); D.use_dof = bool(b); fd = S.focus(t) if getattr(S, "focus", None) else None; D.focus_distance = max(.2, D_ if D_ else fd if fd is not None else (min((PEOPLE[n].B["H"].translation - p).length for n in watched(S)) if watched(S) else d)); D.aperture_fstop = .11 / max(.02, b if not isinstance(b, bool) else .4)
    return S
# ---------------------------------------------------------------- effects for fx=lambda t, X: ...
def pool(X, k, n, make):
    X.S.used.add(k)
    if k not in X.pool: r = random.Random(sum(map(ord, k))); X.pool[k] = [make(r, i) for i in range(n)]; X.pool[k + "_r"] = []; setattr(X, "r_" + k, [[r.random() for _ in range(6)] for _ in range(n)])
    return zip(X.pool[k], getattr(X, "r_" + k))
def burst(X, t, when, pos, n=30, color="#ffb43c", power=11., size=.28, glow=0., life=1.1, colors=None, shape="box", g=22.):
    """pieces fly out of a point and fall: impacts, sparks (glow=6), splashes, confetti (colors=[..])"""
    a = T(when); z = t - a; k = f"b{a:.2f}{color}{n}"; pos = Vector(pos)
    if not 0 <= z < life: return
    for o, r in pool(X, k, n, lambda q, i: part(size, (0, -99, 0), (colors or [color])[i % len(colors or [1])], shape, glow=glow, name="fxbit")):
        w = r[0] * 6.283; u = .35 + .65 * r[1]; v = Vector((cos(w) * u, .5 + r[2], sin(w) * u)) * power * (.5 + .5 * r[3]); q = pos + v * z + Vector((0, -g * z * z, 0)); q.y = max(q.y, .1); place(o, q, (r[4] * 900 * z, r[5] * 900 * z, 0), (.5 + r[3]) * (1 - z / life) ** .5)
def confetti(X, t, when, pos, n=70, life=3.): burst(X, t, when, pos, n, "#f0f", 15., .2, 0, life, ["#ff5d6c", "#ffd23c", "#4fc3f7", "#7ee081", "#c58bff"], "box", 7.)
def puff(X, t, when, pos, color="#efe6d8", n=12, size=1., life=.9):
    """soft dust or smoke: landings, doors, appearing"""
    a = T(when); z = t - a; pos = Vector(pos)
    if not 0 <= z < life: return
    for o, r in pool(X, f"p{a:.2f}{color}", n, lambda q, i: part(1, (0, -99, 0), color, "ball", rough=1, shadow=False, name="fxpuff")): w = r[0] * 6.283; e = 1 - (1 - z / life) ** 3; place(o, pos + Vector((cos(w) * e * 1.7 * size, .3 + r[1] * e * 1.3 * size, sin(w) * e * 1.7 * size)), (0, 0, 0), size * (.4 + .7 * r[2]) * (1 - z / life) ** .7 * min(1, z / .06 + .2))
def ring(X, t, when, pos, color="#ffffff", size=9., life=.5, glow=2.):
    """shock wave on the ground"""
    a = T(when); z = t - a
    if not 0 <= z < life: return
    e = 1 - (1 - z / life) ** 3
    for o, r in pool(X, f"r{a:.2f}", 28, lambda q, i: part((1.15, .16, .3), (0, -99, 0), color, glow=glow, shadow=False, name="fxring")): i = getattr(X, f"r_r{a:.2f}").index(r); w = i / 28 * 6.283; R = size * e; place(o, Vector(pos) + Vector((cos(w) * R, .12, sin(w) * R)), (0, -math.degrees(w) + 90, 0), (.25 * R, 1 - z / life, 1 - z / life))
def rain(X, t, n=140, area=16., color="#a8c4f0"):
    for o, r in pool(X, "rain", n, lambda q, i: part((.03, .9, .03), (0, -99, 0), color, glow=.6, shadow=False, name="fxrain")): c = X.S.campos or Vector(); y = (r[2] - t * (1.5 + r[3] * .4)) % 1; place(o, (c.x + (r[0] - .5) * 2 * area, y * 16, c.z - 3 - r[1] * area * 1.6), (0, 0, 4))
def snow(X, t, n=140, area=16.):
    for o, r in pool(X, "snow", n, lambda q, i: part(.12, (0, -99, 0), "#ffffff", "ball", glow=.4, shadow=False, name="fxsnow")): c = X.S.campos or Vector(); y = (r[2] - t * (.10 + r[3] * .05)) % 1; place(o, (c.x + (r[0] - .5) * 2 * area + sin(t + r[4] * 9) * .6, y * 15, c.z - 3 - r[1] * area * 1.6))
# ---------------------------------------------------------------- job from bf.py
OUT = {}
def w_out(S, t):
    """keep= : who or what must stay in the picture"""
    from bpy_extras.object_utils import world_to_camera_view as wc
    for k in S.cam.get("keep", []):
        q = wc(bpy.context.scene, S.ob, (K @ vec(S, k, t).to_4d()).to_3d())
        if not (.02 < q.x < .98 and .02 < q.y < .98 and q.z > 0): OUT.setdefault((S.i, str(k)), t)
def say(x): sys.stdout.flush(); os.write(_FD[0] if _FD else 1, (x + "\n").encode("utf8"))
def curves(ob):
    """animation curves of an object, old and new Blender"""
    a = ob.animation_data.action
    try: return a.fcurves
    except AttributeError: return a.layers[0].strips[0].channelbag(ob.animation_data.action_slot).fcurves
def keyed(ob, path, V, first=1, step=False):
    """values per frame -> real keys (only where something changes)"""
    V = np.asarray(V, float).reshape(len(V), -1); d = np.abs(np.diff(V, axis=0)).max(1) > 1e-5 if len(V) > 1 else np.zeros(0, bool)
    if not d.any():
        x, _, k = path.rpartition("."); q = ob.path_resolve(x) if x else ob; setattr(q, k, V[0].tolist() if V.shape[1] > 1 else type(getattr(q, k))(V[0, 0])); return
    I = np.nonzero(np.r_[True, d] | np.r_[d, True])[0]; ob.keyframe_insert(path, frame=first); C = [c for c in curves(ob) if c.data_path == path]
    for c in C:
        k = c.keyframe_points; k.add(len(I) - len(k)); k.foreach_set("co", np.stack([I + first, V[I, c.array_index if V.shape[1] > 1 else 0]], 1).ravel().astype(np.float32))
        for q in k: q.interpolation = "CONSTANT" if step else "LINEAR"
        c.update()
def export(out, n):
    """the film as a normal .blend: one camera per shot bound to a marker (= the cuts), everything keyed"""
    s = bpy.context.scene; s.render.fps = FPS; s.frame_start, s.frame_end = 1, n; settings(FILM, "final"); O = [o for o in s.objects if o.type in ("MESH", "LIGHT") and not o.name.startswith("Sky")]; R = {}; Z = {S.i: [] for S in SH}; LI = {}; W = s.world.node_tree if s.world and "bg" in LIT else None; WV = {}
    for i in range(n):
        S = frame(i / FPS + .002)
        for o in [o for o in s.objects if o.type in ("MESH", "LIGHT")]: l, q, z = o.matrix_basis.decompose(); r = R.setdefault(o, dict(at=i, l=[], q=[], z=[], h=[])); r["q"] and q.dot(r["q"][-1]) < 0 and q.negate(); [r[k].append(v) for k, v in zip("lqzh", (tuple(l), q.copy(), tuple(z), float(o.hide_render)))]
        [LI.setdefault(o, []).append((o.data.energy, *o.data.color)) for o in s.objects if o.type == "LIGHT"]
        if W: [WV.setdefault(f'nodes["{LIT[k].name}"].outputs[0].default_value', []).append(tuple(LIT[k].outputs[0].default_value)) for k in ("up", "mid", "low")]; WV.setdefault(f'nodes["{LIT["bg"].name}"].inputs[1].default_value', []).append(LIT["bg"].inputs[1].default_value)
        c = S.ob; l, q, _ = c.matrix_basis.decompose(); w = Z[S.i]; w and q.dot(w[-1][2]) < 0 and q.negate(); w.append((i, tuple(l), q.copy(), c.data.lens, c.data.dof.focus_distance))
    for o, r in R.items():
        o.rotation_mode = "QUATERNION"; a = r["at"] + 1; keyed(o, "location", r["l"], a); keyed(o, "rotation_quaternion", [tuple(q) for q in r["q"]], a); keyed(o, "scale", r["z"], a)
        for p in ("hide_render", "hide_viewport"): keyed(o, p, [1.] * (a - 1) + r["h"], 1, True)
    for o, v in LI.items(): a = n - len(v) + 1; keyed(o.data, "energy", [x[0] for x in v], a); keyed(o.data, "color", [x[1:] for x in v], a)
    for k, v in WV.items(): keyed(W, k, v)
    for S in SH:
        w = Z[S.i]
        if not w: continue
        a = w[0][0] + 1; keyed(S.ob, "location", [x[1] for x in w], a); keyed(S.ob, "rotation_quaternion", [tuple(x[2]) for x in w], a); keyed(S.ob.data, "lens", [x[3] for x in w], a); keyed(S.ob.data, "dof.focus_distance", [x[4] for x in w], a); m = s.timeline_markers.new(f"{S.i:02d} {S.place}", frame=a); m.camera = S.ob
    s.sequence_editor_create()
    for l in PLAN["lines"]:
        if os.path.exists(l["file"]):
            try: q = s.sequence_editor.strips if hasattr(s.sequence_editor, "strips") else s.sequence_editor.sequences; x = q.new_sound(f"L{l['n']} {l['who']}", os.path.abspath(l["file"]), 1, round((l["a"] - l["cut"][0]) * FPS) + 1); x.frame_offset_start = round(l["cut"][0] * FPS)
            except Exception as e: say(f"@P note: voice line {l['n']} is not in the file ({e})")
    s.camera = SH[0].ob; s.frame_set(1); bpy.ops.file.pack_all(); bpy.ops.wm.save_as_mainfile(filepath=out)
def around(name=None, sec=None):
    """walk round a place: 8 directions and from above"""
    L = []
    for k in [name] if name else dict.fromkeys(S.place for S in SH):
        S = next((S for S in SH if S.place == k), None)
        if not S: raise ValueError(f"place '{k}' is in no shot")
        L += [((float(sec) if sec else S.a + .05) + i * 1e-6, k) for i in range(9)]
    return L
def look_round(t, i, k):
    S = next(S for S in SH if S.place == k); world(S, t); [f.show(False) for f in PEOPLE.values()]; [h.show(False) for h in S.hold.values()]; P = S.P; q = [where(P, v).translation for v in P.spots.values()] or [Vector()]; m = sum(q, Vector()) / len(q); m.y = P.ground(m.x, m.z) if P.ground else 0; a = i * pi / 4; b = P.box; r = (lambda x: Vector(x))
    if i == 8: p, z = m + r((0, 22, .1)) if b else m + r((0, 80, 60)), m
    elif b: c = r(((b[0] + b[1]) / 2, 0, (b[2] + b[3]) / 2)); p, z = c + r((sin(a) * (b[1] - b[0]) * .42, 5, cos(a) * (b[3] - b[2]) * .42)), c + r((0, 3.5, 0))
    else: p, z = m + r((0, 5.5, 0)), m + r((sin(a) * 30, 6.5, cos(a) * 30))
    R = bpy.context.scene.render; R.resolution_x, R.resolution_y = 1920, 1080; o = S.ob; o.matrix_basis = Matrix.LocRotScale((K @ p.to_4d()).to_3d(), (K.to_3x3() @ (z - p)).to_track_quat("-Z", "Y"), None); o.data.angle_y = rad(64); o.data.clip_start = 12 if i == 8 and b else .1; o.data.dof.use_dof = False; bpy.context.scene.camera = o; LIT["key"].data.energy = 0; return S
def shelf(job):
    """one picture per model"""
    global FILM; _index(); studio(); light("day"); FILM = dict(format="16:9"); settings(FILM, "sheet"); s = bpy.context.scene; s.render.resolution_x = s.render.resolution_y = 300; s.render.resolution_percentage = 100; part((900, .1, 900), (0, -.05, 0), "#96aa8c", r=0); c = bpy.data.cameras.new("c"); c.clip_end = 3000; c.sensor_fit = "VERTICAL"; c.angle_y = rad(24); o = bpy.data.objects.new("c", c); s.collection.objects.link(o); s.camera = o; O = []; hold_out(True)
    for i, n in enumerate(job["names"]):
        t = put(n); bpy.context.view_layer.update(); B = np.array([(KI @ (ob.matrix_world @ Vector(q)).to_4d())[:3] for ob, _ in t.parts for q in ob.bound_box]); a, b = B.min(0), B.max(0); g = b - a; t.move(mov(-(a[0] + b[0]) / 2, -a[1] + (.1 if g[1] < .5 else 0), -(a[2] + b[2]) / 2)); z = Vector((0, g[1] / 2, 0)); p = z + Vector((-.45, .36, .82)).normalized() * max(g[1], math.hypot(g[0], g[2]), .3) * 2.9
        o.matrix_basis = Matrix.LocRotScale((K @ p.to_4d()).to_3d(), (K.to_3x3() @ (z - p)).to_track_quat("-Z", "Y"), None); f = os.path.abspath(f"{job['dir']}/{i:05d}.jpg"); s.render.filepath = f; bpy.ops.render.render(write_still=True); t.show(False); O.append(" x ".join(f"{x:.1f}" for x in g))
    hold_out(False); json.dump(dict(sizes=O, shots=[]), open("film.json", "w")); say("@F")
BASE = None
def main(job):
    global BASE
    if job["mode"] == "shelf": bpy.ops.wm.read_factory_settings(use_empty=True); return shelf(job)
    plan = json.load(open("plan.json", encoding="utf8")); G = {k: v for k, v in globals().items() if not k.startswith("__")}; G["__name__"] = "scene"
    global PLAN; PLAN = plan; [sys.path.insert(0, os.path.join(ROOT, d)) for d in ("scripts", "blender")]; sys.modules["film"] = me = types.ModuleType("film"); me.__dict__.update(globals()); PRO = None; src = open("scene.py", encoding="utf8").read(); own = re.search(r"""^\s*base\s*=\s*["']([^"']+\.blend)["']""", src, re.M)
    if own:      # the user's own file is the world: opened, never saved over
        if not os.path.exists(own[1]): raise ValueError(f"base file '{own[1]}' not found")
        BASE = own[1]; bpy.ops.wm.open_mainfile(filepath=os.path.abspath(own[1]), load_ui=False, use_scripts=False); [s_.timeline_markers.clear() for s_ in bpy.data.scenes]
    else: bpy.ops.wm.read_factory_settings(use_empty=True)
    if os.path.exists(os.path.join(HERE, "pro.py")): import pro as PRO; PRO.hook(globals()); G.update({k: v for k, v in PRO.__dict__.items() if not k.startswith("_")})
    G["BASE"] = BASE; exec(compile(src, "scene.py", "exec"), G); film = G.get("film")
    if not isinstance(film, dict): raise ValueError("scene.py must end with  film = dict(format=..., cast=..., places=..., shots=[...])")
    load(film, plan)
    F = describe(); m = job["mode"]; n = round(plan["dur"] * FPS); ts = []
    if m == "sheet": ts = [(float(x), "") for x in job["times"]] or [(S.a + (S.b - S.a) * u, str(S.i)) for S in SH for u in (.06, .5, .94)]
    if m == "strip": a = float(job["times"][0]) if job["times"] else 0; b = float(job["times"][1]) if len(job["times"]) > 1 else plan["dur"] - .05; k = 48 if b - a > 1.5 else 24; ts = [(a + (b - a) * i / (k - 1), "") for i in range(k)]
    if m == "cast": ts = lineup()
    if m == "world": ts = around(*job["times"][:2])
    F["looks"] = [[t, l] for t, l in ts]; json.dump(F, open("film.json", "w"), indent=1); say("@F")
    if m == "blend": return export(job["out"], n)
    if m == "shelf": return
    s = bpy.context.scene; D = job["dir"]; os.makedirs(D, exist_ok=True); settings(film, dict(render="draft" if job.get("draft") else "final").get(m, "sheet"))
    if m == "render":
        sel = job.get("shots") or []; I = [i for i in range(n) if (not sel or any(SH[k - 1].a <= i / FPS + .002 < SH[k - 1].b for k in sel)) and (job["a"] is None or i / FPS >= job["a"]) and (job["b"] is None or i / FPS < job["b"])]
        if job.get("draft"): I = [i for i in I if i % 5 == 0]
        if not job.get("neu"): I = [i for i in I if not os.path.exists(f"{D}/{i:05d}.jpg")]
        L = [(i, i / FPS + .002) for i in I]
    else: L = [(i, t) for i, (t, _) in enumerate(ts)]; s.render.resolution_percentage = 40 if m != "strip" else 24
    t0 = _clock.time(); near = {}; OUT.clear(); hold_out(True)
    for j, (i, t) in enumerate(L):
        S = lineup(t) if m == "cast" else look_round(t, i % 9, ts[i][1]) if m == "world" else frame(t); f = os.path.abspath(f"{D}/{i:05d}.jpg"); s.render.filepath = f + ".tmp.jpg"
        if m in ("sheet", "strip"):
            bpy.context.view_layer.update(); p, z, *_ = camera(S, t, S.dw, S.dd); d = (z - p).normalized(); u = 0 if S.cam.get("ok") or S.src.get("insert") else sum(bool(ray(p, d + side_of(d) * x + Vector((0, y, 0)), min(1.6, .2 * (z - p).length), ())) for x in (-.2, 0, .2) for y in (-.3, 0, .3)) / 9; w_out(S, t)
            if u > .3: near.setdefault(S.i, (t, u))
        bpy.ops.render.render(write_still=True); os.replace(f + ".tmp.jpg", f)
        if m == "render" and (j == 9 or j % 60 == 59): v = (_clock.time() - t0) / (j + 1); hold_out(False); say(f"@P {j + 1}/{len(L)}  {v:.2f} s per frame, about {(len(L) - j - 1) * v / 60:.1f} min left"); hold_out(True)
    hold_out(False); [say(f"@P ! shot {i}: outside the picture: {k} (first at {t:.1f} s)") for (i, k), t in OUT.items()]; [say(f"@P ! shot {i} ({t:.1f} s): something fills {u:.0%} of the picture right in front of the lens") for i, (t, u) in near.items()]; m == "render" and say(f"@P filmed {len(L)} frames in {(_clock.time() - t0) / 60:.1f} min")
_FD = []
def hold_out(on):
    """Blender talks a lot while rendering: keep that out of the report"""
    sys.stdout.flush()
    if on: _FD[:] = [os.dup(1)]; n = os.open(os.devnull, os.O_WRONLY); os.dup2(n, 1); os.close(n)
    elif _FD: os.dup2(_FD[0], 1); os.close(_FD.pop())
def lineup(t=None):
    """everybody side by side, front and back"""
    N = sorted(PEOPLE); R = [N[i:i + 6] for i in range(0, len(N), 6)]
    if t is None: return [(i * 2 + b, "  ".join(r)) for i, r in enumerate(R) for b in (0, 1)]
    r = R[int(t) // 2]; S = SH[0]; light("day"); [vis(o, False) for P in PLACES.values() for o in P.obs]; [x.m.show(False) for q in SH for x in q.props]; [h.show(False) for q in SH for h in q.hold.values()]
    if not hasattr(S, "floor"): S.floor = part((400, .1, 400), (0, -.05, 0), "#8b96a6", r=0)
    for n, f in PEOPLE.items():
        f.show(n in r)
        if n in r: f.face("calm"); f.pose(mov((r.index(n) - (len(r) - 1) / 2) * 3.4, 0, 0) @ Ry(180 + (14 if int(t) % 2 == 0 else 168)), base(1, {}), {})
    bpy.context.scene.render.resolution_x, bpy.context.scene.render.resolution_y = 1920, 900; p, z = Vector((0, 4.4, 21)), Vector((0, 2.9, 0)); S.ob.matrix_basis = Matrix.LocRotScale((K @ p.to_4d()).to_3d(), (K.to_3x3() @ (z - p)).to_track_quat("-Z", "Y"), None); S.ob.data.angle_y = rad(24); S.ob.data.dof.use_dof = False; bpy.context.scene.camera = S.ob; LIT["key"].data.energy = 0; return S
if __name__ == "__main__" and "--" in sys.argv:
    try: main(json.load(open(sys.argv[sys.argv.index("--") + 1], encoding="utf8"))); say("@OK")
    except Exception as e:
        hold_out(False); import traceback; q = [x for x in traceback.extract_tb(e.__traceback__) if x.filename.endswith("scene.py")]; say("@ERR " + f"scene.py{f' line {q[-1].lineno}' if q else ''}: {type(e).__name__}: {e}"); os.environ.get("BF_DEBUG") and traceback.print_exc(); sys.stdout.flush(); os._exit(3)
