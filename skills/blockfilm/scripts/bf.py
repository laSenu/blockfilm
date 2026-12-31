#!/usr/bin/env python3
"""BlockFilm - make narrated Roblox videos in Roblox Studio or Blender. Run every command inside your video folder (or pass --dir FOLDER).

  setup                 check this computer and say what is missing. After the user's yes: setup --install [--voice] [--engine studio|blender|both]
  new NAME [--blender]  make a video folder with story.txt and scene.lua (Roblox Studio) or scene.py (Blender). All commands below work in both
  blend                 (Blender) saves NAME.blend: every shot a real camera, every cut a marker, everything keyed, to go on by hand
  me [key=value ...]    what this user likes (kept for all videos): me format=9:16 voice=own
  voice                 one sound file per line of story.txt + word times -> plan.json   (own files in voice/ are never overwritten)
  sheet [t1 t2 ...]     load the scene, check every camera, write sheet.jpg (3 pictures per shot, or the seconds you name)
  render [--shots 2,5] [--from a --to b] [--all]     film the frames (about 1 s each, run it in the background)
  strip [FROM TO]       48 small pictures from this time range -> strip.jpg: shows MOVEMENT, warns about light jumps and things in front of the lens
  render --draft        only every 5th frame into draft/, always fresh; then: finish --draft -> NAME_draft.mp4
  finish                sound + captions + transitions -> NAME.mp4, then checks it
  sound                 only the sound mix (sound.wav)
  outfit NAME STYLE #color1 [#color2]                own shirt or pants (tee plain stripes sweater hoodie jacket overall suit | jeans joggers shorts skirt)
  cast                       everybody of scene.lua side by side, front and back -> cast.jpg
  avatar ROBLOXNAME [CAST]   the user's own Roblox character as a cast line (hair, skin, classic shirt and trousers; girl: --body girl6)
  model [NAME]          build your own 3D models from models/*.py (scripts/shape.py) -> models.jpg, then BF.put("NAME", ...) in scene.lua
  world [PLACE [SEC]]   look around in your places (at this second of the film), 8 directions and from above -> world_PLACE.jpg, plus the check for broken things
  gallery [WORDS]       picture of the small models on the shelf whose name contains WORDS
  lua FILE|"code"       run Luau in Studio (BF is available)
  close                 clear the stage and put the user's own world back
options: --dir FOLDER   --studio NAME (when several places are open)"""
import hashlib, glob, sys, os, json, re, shutil, subprocess, time, math, argparse
sys.dont_write_bytecode = True; HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE); sys.path.insert(0, HERE)
try: sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception: pass
import pc, blend; pc.paths(); CFGF = os.path.join(os.path.expanduser("~"), ".blockfilm", "config.json"); CFG = json.load(open(CFGF)) if os.path.exists(CFGF) else {}
FPS = 30; VOICES = dict(NARRATOR="am_michael", boy="am_puck", girl="af_heart", kid="af_nova", man="am_onyx", woman="bf_emma")
def save_cfg(): os.makedirs(os.path.dirname(CFGF), exist_ok=True); json.dump(CFG, open(CFGF, "w"), indent=1)
def studio():
    from studio import Studio
    global ST
    if "ST" not in globals(): ST = Studio(A.studio or CFG.get("studio"))
    return ST
try: import wardrobe as PLUS
except ImportError: PLUS = None
def luafile(n): return open(os.path.join(ROOT, "studio", n + ".lua"), encoding="utf8").read().replace('"faces/"', f'"{facedir()}/"')
def facedir():      # Roblox remembers pictures by name until Studio restarts: changed faces get a new folder name
    global FD
    if "FD" not in globals():
        import hashlib; h = hashlib.md5(); d = os.path.join(ROOT, "assets", "faces")
        for f in sorted(os.listdir(d)): h.update(f.encode() + open(os.path.join(d, f), "rb").read())
        FD = "faces_" + h.hexdigest()[:8]
    return FD
def boot():
    s = studio(); import hashlib; v = hashlib.md5("".join(luafile(n) for n in ("cast", "plus") if os.path.exists(os.path.join(ROOT, "studio", n + ".lua"))).encode()).hexdigest()[:8]; s.lua(f'_G.BF_VER="{v}" return 1')   # new version = characters are built again
    [s.lua(luafile(n).replace("__INDEX__", "(function() " + luafile("mesh_index") + " end)()") if n == "core" else luafile(n)) for n in ("core", "world", "cast", "film", "flex", "check")]; s.lua("return _G.BF.open()"); PLUS and PLUS.boot(s, luafile)
# ---------------------------------------------------------------- setup
def assets(quiet=False):
    from studio import content_dir
    D = content_dir()
    if not D: sys.exit("Roblox Studio was not found.")
    for d in D:
        z = os.path.join(d, "blockfilm"); n = 0
        for w, _, F in os.walk(os.path.join(ROOT, "assets")):
            r = os.path.relpath(w, os.path.join(ROOT, "assets")); r = facedir() + r[5:] if r.split(os.sep)[0] == "faces" else r
            for x in F:
                a, b = os.path.join(w, x), os.path.join(z, r, x)
                if not os.path.exists(b) or os.path.getsize(a) != os.path.getsize(b) or os.path.getmtime(a) > os.path.getmtime(b) + 1: os.makedirs(os.path.dirname(b), exist_ok=True); shutil.copy2(a, b); n += 1
        if n or not quiet: print(f"assets: {n} new files -> {z}")
def setup():
    def st(): assets(); s = studio(); print("ok      Studio place:", s.name); print("ok      models load:", s.lua('local a=game:GetService("AssetService"):CreateEditableMeshAsync(Content.fromUri("rbxasset://blockfilm/mesh/Mug.mesh")) return #a:GetVertices().." vertices"'))
    pc.setup(A, CFG, save_cfg, dict(voice=install_voice, studio=st))
def scene(): return "scene.py" if blend.here() else "scene.lua"
def install_voice():
    d = os.path.join(os.path.dirname(CFGF), "voice"); py = os.path.join(d, "Scripts" if os.name == "nt" else "bin", "python"); os.makedirs(d, exist_ok=True)
    subprocess.check_call([sys.executable, "-m", "venv", d]); subprocess.check_call([py, "-m", "pip", "install", "-q", "kokoro-onnx", "faster-whisper", "soundfile"]); import urllib.request
    for n in ("kokoro-v1.0.onnx", "voices-v1.0.bin"):
        z = os.path.join(d, n)
        if not os.path.exists(z): print("downloading", n); urllib.request.urlretrieve("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0/" + n, z + ".part"); os.replace(z + ".part", z)
    CFG.update(voice_python=py, model_dir=d); save_cfg(); print("ok    voices installed")
# ---------------------------------------------------------------- story -> voice -> plan
def new():
    A.rest or sys.exit("new NAME"); n = A.rest[0]; bl = A.blender or A.engine == "blender" or not A.engine and pc.wanted(CFG, pc.look(CFG)[0])[0] == "blender"; sc = "scene.py" if bl else "scene.lua"; os.makedirs(os.path.join(n, "voice"), exist_ok=True)
    for x in ("story.txt", sc):
        if not os.path.exists(os.path.join(n, x)): shutil.copy(os.path.join(ROOT, "templates", x), os.path.join(n, x))
    if not os.path.exists(os.path.join(n, "models")): shutil.copytree(os.path.join(ROOT, "templates", "models"), os.path.join(n, "models"))
    if not os.path.exists(os.path.join(n, "taste.md")): open(os.path.join(n, "taste.md"), "w", encoding="utf8").write("# Taste for this video\n\nsaved for all videos: " + json.dumps(CFG.get("me") or {}) + "\n\nloves:\nhates:\ncolours, light:\npace, humour:\ncharacters:\ndecisions:\n")
    print("made", os.path.abspath(n), f"for {'Blender' if bl else 'Roblox Studio'} - edit story.txt, models/, {sc}. The contents only show how it works: build your own world for your own story")
def story():
    L = []; pause = .22; opt = {}
    for r in open("story.txt", encoding="utf8"):
        r = r.strip()
        if not r or r.startswith("#"): continue
        m = re.match(r"^\(pause ([\d.]+)\)$", r)
        if m: pause = float(m[1]); continue
        m = re.match(r"^@voice\s+(\S+)\s*=\s*(\S+)(?:\s+([\d.]+))?$", r)
        if m: opt[m[1].lower()] = (m[2], float(m[3] or 1.05)); continue
        m = re.match(r"^([A-Za-z_][\w ]{0,24}):\s*(.+)$", r)
        if not m: sys.exit(f"story.txt: this line needs a speaker (NARRATOR: ... or a cast name): {r}")
        L.append(dict(n=len(L) + 1, who=m[1].strip() if m[1].strip().isupper() and m[1].strip() == "NARRATOR" else m[1].strip().lower(), text=m[2], gap=pause)); pause = .16
    if not L: sys.exit("story.txt is empty")
    L[0]["gap"] = min(L[0]["gap"], .1) if L[0]["gap"] == .22 else L[0]["gap"]; return L, opt
def pcm(f, sr=44100):
    import numpy as np; return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ar", str(sr), "-ac", "1", "-f", "f32le", "-"], capture_output=True, check=True).stdout, np.float32).astype(float)
def voicefile(n): return next((f"voice/{p}{n}.{e}" for p in ("", "0") for e in ("mp3", "wav", "m4a", "ogg", "flac") if os.path.exists(f"voice/{p}{n}.{e}")), None)
def worker(job):
    p = CFG.get("voice_python")
    if not p: return None
    r = subprocess.run([p, os.path.join(HERE, "voice_worker.py")], input=json.dumps(job).encode(), capture_output=True); o = r.stdout.decode(errors="replace")
    if "@@" not in o: sys.exit("voice worker failed: " + r.stderr.decode(errors="replace")[-800:])
    return json.loads(o.split("@@")[1])
def zahl(w):
    """ "$2" -> "two dollars", "40" -> "forty": recognised speech is compared with the written words"""
    E = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split(); Z = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()
    def f(n): return E[n] if n < 20 else Z[n // 10] + (" " + E[n % 10] if n % 10 else "") if n < 100 else E[n // 100] + " hundred" + (" " + f(n % 100) if n % 100 else "") if n < 1000 else f(n // 1000) + " thousand" + (" " + f(n % 1000) if n % 1000 else "") if n < 10 ** 6 else f(n // 10 ** 6) + " million" + (" " + f(n % 10 ** 6) if n % 10 ** 6 else "") if n < 10 ** 9 else str(n)
    m = re.fullmatch(r"\W*?(\$?)(\d[\d,]*)(?:\.(\d\d))?(%?)\W*", w)
    if not m: return re.split(r"(?<=\w)-(?=\w)", w)
    n = int(m[2].replace(",", "")); return (f(n) + (" dollars" if m[1] else "") + (" " + f(int(m[3])) if m[3] and int(m[3]) else "") + (" percent" if m[4] else "")).split()
def hoeren(L): return [(x, a + (b - a) * i / len(q), a + (b - a) * (i + 1) / len(q)) for w, a, b in ((y[0], y[1], y[2]) for y in L) for q in [zahl(w.strip())] for i, x in enumerate(q)]
def align(text, words, a, b):
    """story words get the times of the recognised words (difflib), gaps are filled by length"""
    import difflib; W = text.split(); nm = lambda w: re.sub(r"[^\w']", "", w.lower()); W = [w for w in W if nm(w)]; T = [None] * len(W); hits = 0
    if words:
        words = hoeren(words)
        for x in difflib.SequenceMatcher(None, [nm(w) for w in W], [nm(w[0]) for w in words], autojunk=False).get_matching_blocks():
            for k in range(x.size): T[x.a + k] = (words[x.b + k][1], words[x.b + k][2]); hits += 1
    i = 0
    while i < len(W):
        if T[i]: i += 1; continue
        j = i
        while j < len(W) and not T[j]: j += 1
        lo = T[i - 1][1] if i else a; hi = T[j][0] if j < len(W) else b; g = [len(nm(w)) + 1.6 + (1.8 if w[-1] in ",.!?" else 0) for w in W[i:j]]; t = lo
        for k in range(i, j): d = (hi - lo) * g[k - i] / sum(g); T[k] = (t, t + d * .92); t += d
        i = j
    return [dict(w=w, a=max(a, p), b=min(b, max(q, p + .05))) for w, (p, q) in zip(W, T)], hits
def voice():
    import numpy as np; L, opt = story(); os.makedirs("voice", exist_ok=True); S = []; types = casttypes(); mf = "voice/_made.json"; made = json.load(open(mf)) if os.path.exists(mf) else {}
    for l in L:
        f = voicefile(l["n"]); d = opt.get(l["who"].lower()) or (VOICES.get("NARRATOR") if l["who"] == "NARRATOR" else VOICES[types.get(l["who"], "man" if PLUS else "boy")], 1.08); key = [l["text"], *d]
        if f and str(l["n"]) in made and made[str(l["n"])] != key: os.remove(f); f = None          # only files this tool made are replaced
        if not f: S.append(dict(text=l["text"], voice=d[0], speed=d[1], out=f"voice/{l['n']}.wav")); made[str(l["n"])] = key
    md = CFG.get("model_dir", "")
    if S:
        if not CFG.get("voice_python"): sys.exit("No recording for line " + ", ".join(re.sub(r"\D", "", x["out"]) for x in S) + ". Put your own files into voice/ (1.mp3, 2.mp3 ...) or install computer voices: bf.py setup --voice")
        worker(dict(say=S, model=f"{md}/kokoro-v1.0.onnx", voices=f"{md}/voices-v1.0.bin")); json.dump(made, open(mf, "w"))
    F = [voicefile(l["n"]) for l in L]; w = worker(dict(words=F, whisper_dir=md or None)) or {}
    if "error" in w: print("note: word times are estimated (", w["error"], ")")
    t = 0; zu = 0
    for l, f in zip(L, F):
        x = pcm(f); e = np.sqrt(np.convolve(x ** 2, np.ones(882) / 882, "same")); q = np.nonzero(e > max(.004, e.max() * .035))[0]
        if not len(q): sys.exit(f"{f} is silent")
        a, b = max(0, q[0] / 44100 - .04), min(len(x) / 44100, q[-1] / 44100 + .09); W, h = align(l["text"], w.get(f), a, b); zu += len(W); t += l["gap"]; o = t - a
        l.update(file=f, cut=[a, b], a=t, b=t + b - a, words=[dict(w=c["w"], a=round(c["a"] + o, 3), b=round(c["b"] + o, 3)) for c in W], heard=h); t = l["b"]
    tl = tail(); P = dict(dur=round(t + (float(tl[1]) if tl else .7), 3), lines=L); json.dump(P, open("plan.json", "w"), indent=1)
    for l in L: print(f"L{l['n']}  {l['a']:6.2f}-{l['b']:6.2f}  {l['who']:<9} {l['text']}" + ("" if not w or "error" in w or l["heard"] >= .7 * len(l["words"]) or len(l["words"]) < 4 else f"   <- only {l['heard']}/{len(l['words'])} words recognised, listen to it"))
    print(f"length {P['dur']:.1f} s   {zu / P['dur'] * 60:.0f} words/min   ->  plan.json")
def tail(): return re.search(r"\btail\s*=\s*([\d.]+)", open(scene(), encoding="utf8").read()) if os.path.exists(scene()) else None
def casttypes():
    if blend.here(): return {m[1].lower(): m[2] for m in re.finditer(r"""["']?(\w+)["']?\s*[=:]\s*(?:dict\(|\{)[^{}()]*?["']?type["']?\s*[=:]\s*["'](\w+)["']""", open("scene.py", encoding="utf8").read())}
    if not os.path.exists("scene.lua"): return {}
    s = open("scene.lua", encoding="utf8").read(); T = {m[1].lower(): m[2] for m in re.finditer(r"(\w+)\s*=\s*\{[^{}]*?type\s*=\s*\"(\w+)\"", s)}; PLUS and T.update(PLUS.types(s)); return T
# ---------------------------------------------------------------- scene
def timed():
    tl = tail()
    if not os.path.exists("plan.json") or os.path.getmtime("plan.json") < os.path.getmtime("story.txt") or abs(json.load(open("plan.json"))["dur"] - json.load(open("plan.json"))["lines"][-1]["b"] - (float(tl[1]) if tl else .7)) > .01: voice()
def klang(F):
    from sound import SFX; bad = sorted({str(x) for q in F["sounds"] for x in (q.values() if isinstance(q, dict) else q) if isinstance(x, str) and x not in SFX and not glob.glob("sfx/" + x + "*")})
    if bad: sys.exit("unknown sound: " + ", ".join(bad) + ". Sounds: " + ", ".join(sorted(SFX)) + "   (or put your own file into sfx/)")
def bl(mode, **k):
    """the same command, filmed by Blender"""
    timed(); os.path.isdir("models") and built(); return blend.run(CFG, mode, **k)
def pics(mode, times=()):
    """-> film, pictures [(PIL image, seconds, label)]"""
    from PIL import Image; import tempfile; d = tempfile.mkdtemp(prefix="blockfilm_"); F = bl(mode, times=list(times), dir=d); klang(F); r = [(Image.open(f"{d}/{i:05d}.jpg").convert("RGB"), t, l) for i, (t, l) in enumerate(F["looks"])]; shutil.rmtree(d, ignore_errors=True); return F, r
def load():
    timed()
    assets(True); boot(); s = studio(); sc = open("scene.lua", encoding="utf8").read()
    if os.path.isdir("art"):
        from studio import content_dir
        for f in os.listdir("art"):      # Roblox remembers pictures by name: a new name for every new content
            n, e = os.path.splitext(f); h = f"{n}_{hashlib.md5(open('art/' + f, 'rb').read()).hexdigest()[:8]}{e}"
            for d in content_dir(): os.makedirs(os.path.join(d, "blockfilm", "art"), exist_ok=True); shutil.copy("art/" + f, os.path.join(d, "blockfilm", "art", h))
            sc = sc.replace("art/" + f, "art/" + h).replace(f'"{f}"', f'"{h}"')
    miss = [m for m in re.findall(r"blockfilm/art/([\w-]+\.\w+)", sc) if not re.search(r"_[0-9a-f]{8}\.", m)]
    if miss: sys.exit("scene.lua uses pictures that are not in the folder art/: " + ", ".join(miss))
    if PLUS: PLUS.send(s)
    models(s)
    pl = open("plan.json", encoding="utf8").read(); sc = REIHE % sc if globals().get("NURCAST") else sc; k = "local BF=_G.BF local V,CF,C,A,at=BF.V,BF.CF,BF.C,BF.A,BF.at "
    try: s.lua(k + "_G.BF_FILM=(function() " + sc + "\nend)() return 1")
    except RuntimeError as e: sys.exit("scene.lua: " + re.sub(r"^.*AssistantCommand:(\d+): ", lambda m: f"line {m[1]}: ", str(e), flags=re.S))
    try: r = s.lua('return _G.BF.load(_G.BF_FILM,game:GetService("HttpService"):JSONDecode([==[' + json.dumps(json.loads(pl)) + "]==]))")
    except RuntimeError as e: sys.exit("scene.lua: " + re.sub(r'^.*AssistantCommand:\d+: ', '', str(e), flags=re.S))
    F = json.loads(r); json.dump(F, open("film.json", "w"), indent=1); mus = s.lua('local m=_G.BF_FILM.music local o={} if type(m)=="string" then m={{0,m}} end for _,x in m or {{0,"tropic"}} do table.insert(o,{_G.BF.time(x[1]),x[2],x[3] or 1}) end return game:GetService("HttpService"):JSONEncode({music=o,captions=_G.BF_FILM.captions or {},filter=_G.BF_FILM.filter})')
    F.update(json.loads(mus)); json.dump(F, open("film.json", "w"), indent=1)
    klang(F)
    s.lua('local c=game:GetService("ContentProvider") local l={} for _,f in _G.BF.act do for _,i in f.faces do table.insert(l,i) end for _,i in f.m:GetDescendants() do if i:IsA("Clothing") then table.insert(l,i) end end end pcall(function() c:PreloadAsync(l) end) return 1'); return F
def built():
    """builds models/*.py (only when changed)"""
    P = sorted(glob.glob("models/*.py"))
    if not P: return {}
    import shape; h = hashlib.md5(b"".join(open(p, "rb").read() for p in P + [os.path.join(HERE, "shape.py")])).hexdigest(); c = "models/_built"; f = c + "/index.json"
    J = json.load(open(f)) if os.path.exists(f) else {}
    if J.get("hash") != h:
        shutil.rmtree(c, ignore_errors=True); t0 = time.time()
        try: IX, info = shape.build(P, c)
        except Exception as e:
            import traceback; q = [x for x in traceback.extract_tb(e.__traceback__) if "models" in x.filename]; sys.exit(f"models: {type(e).__name__}: {e}" + (f"  ({os.path.basename(q[-1].filename)} line {q[-1].lineno}: {q[-1].line})" if q else ""))
        J = dict(hash=h, index=IX, info=info, seconds=round(time.time() - t0, 1)); json.dump(J, open(f, "w"))
    return J
def models(s):
    """... and puts them into Studio"""
    J = built(); from studio import content_dir; c = "models/_built"
    if not J: return {}
    for d in content_dir():
        z = os.path.join(d, "blockfilm", "mesh")
        for x in glob.glob(c + "/*.mesh"):
            if not os.path.exists(os.path.join(z, os.path.basename(x))): shutil.copy(x, z)
    l = "{" + ",".join(f'["{n}"]=' + "{" + ",".join('{"%s",{%s},{%s}}' % (a, ",".join(map(str, g)), ",".join(map(str, m))) for a, g, m in v) + "}" for n, v in J["index"].items()) + "}"
    s.lua("for k,v in " + l + " do _G.BF.INDEX[k]=v end return 1"); return J
def model():
    if blend.here(): J = built()
    else: s = studio(); boot(); J = models(s)
    if not J: sys.exit("No models yet. Make a folder models/ with a file like tower.py:\n  from shape import *\n  m = Model('Tower')\n  m.box((0,2,0),(4,4,4),'#c8a070',r=.2)\nEverything it can do: scripts/shape.py")
    [print(x) for x in J["info"]]; w = [x.lower() for x in A.rest] or [""]; N = [n for n in J["index"] if any(x in n.lower() for x in w)] or list(J["index"]); shelf(N, "models.jpg")
def world_look():
    if blend.here(): return world_blend()
    from PIL import Image, ImageDraw; F = load(); s = studio(); N = [A.rest[0]] if A.rest else list(dict.fromkeys(S["place"] for S in F["shots"]))
    for k in N:
        S = next((S for S in F["shots"] if S["place"] == k), None)
        if not S: sys.exit(f"place '{k}' is in no shot")
        tz = float(A.rest[1]) if len(A.rest) > 1 else S["a"] + .05; s.lua(f"_G.BF.frame({tz:.3f}) return 1"); r = s.lua('''local BF=_G.BF local P=BF.place BF.keyl.l.Brightness=0 BF.dof.Enabled=false for n,f in BF.act do f.m.Parent=nil end local x,z,n=0,0,0 for _,c in P.spots do if typeof(c)=="CFrame" then x+=c.X z+=c.Z n+=1 end end n=math.max(1,n) return x/n..","..z/n..","..(P.size and P.size[1]/2-1.5 or 0)..","..(P.size and P.size[2]/2 or 0)..","..BF.height(P,x/n,z/n)'''); x, z, w, d, y = map(float, str(r).split(",")); B = []
        for i in range(9):
            a = math.radians(i * 45)
            if i == 8: c = f"CFrame.lookAt(BF.V({x},{y + (11 if w else 95)},{z + (14 if w else 70)}),BF.V({x},{y},{z}))"
            elif w: c = f"CFrame.lookAt(BF.V({w * .8 * math.sin(a)},5,{2 + (d - 1.5) * math.cos(a)}),BF.V(0,4,0))"
            else: c = f"CFrame.lookAt(BF.V({x},{y + 5.5},{z}),BF.V({x + math.sin(a) * 30},{y + 6.5},{z + math.cos(a) * 30}))"
            s.lua(f"local BF=_G.BF local c=workspace.CurrentCamera c.FieldOfView=64 BF.camcf={c} c.CFrame=BF.camcf task.wait(.5) return 1"); B.append(s.shot().convert("RGB").resize((620, 349)))
        o = Image.new("RGB", (1860, 1047)); dr = ImageDraw.Draw(o)
        for i, b in enumerate(B): o.paste(b, (i % 3 * 620, i // 3 * 349)); dr.text((i % 3 * 620 + 6, i // 3 * 349 + 4), "from above" if i == 8 else f"{'from' if w else 'looking'} {i * 45} deg", fill="white")
        o.save(f"world_{k}.jpg", quality=88); print("look at", os.path.abspath(f"world_{k}.jpg"))
    world(F)
def world_blend():
    from PIL import Image, ImageDraw; F, B = pics("world", A.rest)
    for k in dict.fromkeys(l for _, _, l in B):
        o = Image.new("RGB", (1860, 1047)); dr = ImageDraw.Draw(o)
        for i, b in enumerate([b for b, _, l in B if l == k]): o.paste(b.resize((620, 349)), (i % 3 * 620, i // 3 * 349)); dr.text((i % 3 * 620 + 6, i // 3 * 349 + 4), "from above" if i == 8 else f"{i * 45} deg", fill="white")
        o.save(f"world_{k}.jpg", quality=88); print("look at", os.path.abspath(f"world_{k}.jpg"))
def size(F): return (1920, 1080) if F["format"] == "16:9" else (1080, 1920)
def snap(F, t, wait=0):
    from PIL import Image; s = studio(); 
    r = s.lua(f"local ok,e=xpcall(_G.BF.frame,function(e) return tostring(e)..' | '..debug.traceback():sub(1,300) end,{t:.4f})" + (f" task.wait({wait})" if wait else "") + " return ok and 1 or 'ERR '..tostring(_G.BF.wo)..': '..e")
    if str(r).startswith("ERR"): sys.exit("scene.lua, " + re.sub(r"\S*AssistantCommand:(\d+): ", r"line \1: ", str(r)[4:]))
    im = s.shot(); W, H = im.size; b = min(W, round(H * 16 / 9)); h = round(b * 9 / 16); im = im.crop(((W - b) // 2, (H - h) // 2, (W - b) // 2 + b, (H - h) // 2 + h)); return im if F["format"] == "16:9" else im.transpose(Image.ROTATE_90)
REIHE = """local F=(function() %s
end)() local N={} for n in F.cast do table.insert(N,n) end local function z(n) return (n:gsub("%%d+",function(d) return ("%%05d"):format(tonumber(d)) end)) end table.sort(N,function(a,b) return z(a)<z(b) end) local S={} local u=0 for g=1,#N,6 do for _,dreh in {14,168} do local w={} local m=math.min(5,#N-g) for i=0,m do w[N[g+i]]={pos={(i-m/2)*4.6,0,face=dreh},look="ahead"} end table.insert(S,{at=u,place="reihe",who=w,cam={from={0,4.4,24},look={0,2.9,0},fov=36}}) u+=.25 end end
F.places={reihe={function() BF.part(V(400,1,400),CF(0,-.5,0),C(120,130,148)) BF.part(V(400,120,1),CF(0,50,-26),C(188,206,226)) return {m=BF.at(0,0,0)} end,light="day"}} F.shots=S F.format="16:9" F.sounds=nil F.music={{0,"none"}} return F"""
def cast():
    """everybody of scene.lua side by side, front and back"""
    global NURCAST; from PIL import Image, ImageDraw, ImageFont
    if blend.here():
        F, B = pics("cast"); f = ImageFont.truetype(os.path.join(ROOT, "assets", "font", "Nunito.ttf"), 26); o = Image.new("RGB", (1280, 600 * len(B)))
        for i, (b, _, l) in enumerate(B): o.paste(b.resize((1280, 600), Image.LANCZOS), (0, 600 * i)); ImageDraw.Draw(o).text((16, 600 * i + 10), l, font=f, fill="white", stroke_width=4, stroke_fill="#2b1633")
        o.save("cast.jpg", quality=90); print("look at", os.path.abspath("cast.jpg"), "  (left to right by name, front and back)"); return
    NURCAST = True; F = load(); B = [snap(F, S["a"] + .1, 1).resize((1280, 720), Image.LANCZOS).crop((0, 60, 1280, 660)) for S in F["shots"]]; o = Image.new("RGB", (1280, 600 * len(B))); [o.paste(b, (0, 600 * i)) for i, b in enumerate(B)]; f = ImageFont.truetype(os.path.join(ROOT, "assets", "font", "Nunito.ttf"), 30); d = ImageDraw.Draw(o)
    for i, S in enumerate(F["shots"]): d.text((16, 600 * i + 10), "  ".join(sorted(S["who"], key=lambda n: re.sub(r"\d+", lambda m: m[0].zfill(5), n))), font=f, fill="white", stroke_width=4, stroke_fill="#2b1633")
    o.save("cast.jpg", quality=90); print("look at", os.path.abspath("cast.jpg"), "  (left to right by name, front and back). Everyone different, everyone fitting their role?")
def report(F):
    for i, S in enumerate(F["shots"]): print(f"shot {i + 1:2d}  {S['a']:6.2f}-{S['b']:6.2f}  {S['place']:<10} {S['light'] if isinstance(S['light'], str) else 'own':<12} {S['size']}" + ("   <-- BLOCKED" if S["bad"] else "   (free camera on a point: only checked for things right in front of it, look at the picture)" if S.get("blind") else ""))
    l = sum(S["b"] - S["a"] for S in F["shots"]) / len(F["shots"]); print(f"{len(F['shots'])} shots, average {l:.1f} s"); [print("!", w) for w in F["warnings"]] or print("checked cameras: all speakers visible, nothing blocked")
    lang = [str(i + 1) for i, S in enumerate(F["shots"]) if S["b"] - S["a"] > (7 if F["format"] == "9:16" else 9)]; lang and print("! long shots:", ", ".join(lang), "- add a cut, a move or something that happens")
    try: from director import notes
    except ImportError: return
    L = notes(F, json.load(open("plan.json", encoding="utf8"))); print("director: " + (f"{len(L)} notes, fix them or know why not" if L else "no notes")); [print("  >", x) for x in L]
def world(F):
    """flicker and floating things in every place of the film"""
    n = 0
    for k in dict.fromkeys(S["place"] for S in F["shots"]):
        r = studio().lua('local P=_G.BF.go("%s") local ok,l=pcall(_G.BF.check,P) return ok and table.concat(l,"\\n") or ""' % k)
        for x in filter(None, str(r).split("\n")): n += 1; print(f"! place {k}: {x}")
    if not n: print("world: nothing flickers, nothing hangs in the air")
def linse(F, S, t):
    """free camera: is something big right in front of the lens?"""
    if S["size"] != "free": return []
    u, _, w = str(studio().lua('local n,w=_G.BF.close2lens() return ("%.3f"):format(n).."|"..tostring(w)')).partition("|"); return [(F["shots"].index(S) + 1, t, float(u), w)] if float(u) > .3 else []
def sheet():
    from PIL import Image, ImageDraw, ImageFont; BL = blend.here()
    if BL: F, L = pics("sheet", A.rest); report(F)
    else: F = load(); report(F); world(F)
    hoch = F["format"] != "16:9"; f = ImageFont.truetype(os.path.join(ROOT, "assets", "font", "Nunito.ttf"), 20)
    ts = [(float(x), "") for x in A.rest] or [(S["a"] + (S["b"] - S["a"]) * u, f"{i + 1}") for i, S in enumerate(F["shots"]) for u in (.06, .5, .94)]; B = []; w, h = (230, 409) if hoch else (420, 236); n = (9 if hoch else 6 if not A.rest else 4)
    if A.rest: n = min(n, len(ts)); w, h = (430, 764) if hoch and len(ts) <= 4 else (w, h)
    alt = None; U = words(json.load(open("plan.json"))); deck = {}; nah = []
    if BL: B = [(cap(im.resize(size(F)), t, F, U, *size(F)), l + f" {t:.1f}") for im, t, l in L]; ts = []
    for t, l in ts: S = next((S for S in F["shots"] if S["a"] <= t < S["b"]), F["shots"][-1]); im = snap(F, t, .7 if S is not alt else .12); W, H = size(F); B.append((cap(im.convert("RGB").resize((W, H)), t, F, U, W, H), l + f" {t:.1f}")); alt = S; ke = str(studio().lua("return _G.BF.kept()") or ""); ke and print(f"! {t:.1f} s: outside the picture: {ke}"); v = str(studio().lua(f"return _G.BF.covered({t:.4f})") or ""); v not in ("", "None") and deck.setdefault((F["shots"].index(S) + 1, v), t); nah.extend(linse(F, S, t))
    for i, t, u, wer in nah: print(f"! shot {i} ({t:.1f} s): {wer} fills {u:.0%} of the picture right in front of the free camera. Wanted? If not, move from=")
    for (i, v), t in deck.items(): print(f"! shot {i} ({t:.1f} s): something in a hand covers the face of {v}. Lower it: hold={{..., y=-.4}}")
    N = 0
    for k in range(0, len(B), n * (3 if hoch else 6)):
        q = B[k:k + n * (3 if hoch else 6)]; o = Image.new("RGB", (n * w, -(-len(q) // n) * h), (20, 20, 24)); d = ImageDraw.Draw(o)
        for i, (b, l) in enumerate(q): o.paste(b.resize((w - 3, h - 3), Image.LANCZOS), (i % n * w, i // n * h)); d.text((i % n * w + 6, i // n * h + 3), l, font=f, fill="white", stroke_width=2, stroke_fill="black")
        N += 1; z = f"sheet{N if N > 1 else ''}.jpg"; o.save(z, quality=88); print("look at", os.path.abspath(z))
def strip():
    """movement in one picture"""
    from PIL import Image, ImageDraw, ImageFont; import numpy as np; BL = blend.here(); F, L = pics("strip", A.rest) if BL else (load(), []); hoch = F["format"] != "16:9"; a = float(A.rest[0]) if A.rest else 0; b = float(A.rest[1]) if len(A.rest) > 1 else F["dur"] - .05; n = 48 if b - a > 1.5 else 24; ts = np.linspace(a, b, n); w, h = (150, 267) if hoch else (300, 169); c = 16 if hoch else 8
    f = ImageFont.truetype(os.path.join(ROOT, "assets", "font", "Nunito.ttf"), 15); o = Image.new("RGB", (c * w, -(-n // c) * h), (20, 20, 24)); d = ImageDraw.Draw(o); alt = None; hell = None; sprung = []; nah = {}; aus = {}; ab = (b - a) / (n - 1)
    for k, t in enumerate(ts):
        S = next((i for i, S in enumerate(F["shots"]) if S["a"] <= t < S["b"]), len(F["shots"]) - 1); im = (L[k][0] if BL else snap(F, t, .5 if S != alt else .04).convert("RGB")).resize((w - 2, h - 2)); g = float(np.asarray(im.convert("L")).mean()); r = ["0", ""] if BL else str(studio().lua('return ("%.2f"):format(_G.BF.close2lens()).."|".._G.BF.kept()')).split("|")
        if S == alt and abs(g - hell) > 34: sprung.append(t)
        if float(r[0]) > .15: nah.setdefault(S + 1, []).append(t)
        if r[1]: aus.setdefault((S + 1, r[1]), []).append(t)
        o.paste(im, (k % c * w, k // c * h)); d.text((k % c * w + 4, k // c * h + 1), f"{t:.2f}", font=f, fill="#ffd84a" if S != alt and k else "white", stroke_width=2, stroke_fill="black"); alt, hell = S, g
    o.save("strip.jpg", quality=88); print("look at", os.path.abspath("strip.jpg"), f"  one picture every {ab:.2f} s, yellow time = new shot")
    Z = lambda L: ", ".join(f"{x:.2f}" for x in L[:8])
    if sprung: print("! brightness jumps inside a shot at", Z(sprung), "s. Wanted? If not, look at light=, daylight and lamps there")
    if any(sum(1 for y in sprung if x <= y < x + 1) > 3 for x in sprung): print("! more than 3 light jumps within one second can harm people with photosensitive epilepsy: make them slower or softer")
    for i, L in nah.items(): print(f"! shot {i}: something is right in front of the lens at {Z(L)} s")
    for (i, k), L in aus.items(): print(f"! shot {i}: outside the picture: {k} at {Z(L)} s")
    sprung or nah or aus or print("no light jumps" + ("" if BL else ", nothing in front of the lens"))
def render():
    if blend.here():
        neu = bool(A.draft or A.shots or A.all or A.a is not None or A.b is not None); alt = glob.glob("frames/*.jpg")
        if not neu and alt and os.path.getmtime(alt[0]) < max(os.path.getmtime("scene.py"), os.path.getmtime("plan.json") if os.path.exists("plan.json") else 0): print("! scene or voice changed after some frames were filmed. Old frames are kept; film changed shots with --shots N or everything with --all")
        def told(F): klang(F); report(F)
        timed(); os.path.isdir("models") and built(); return blend.run(CFG, "render", dir="draft" if A.draft else "frames", draft=A.draft, neu=neu, shots=[int(x) for x in (A.shots or "").split(",") if x], a=A.a, b=A.b, told=told)
    F = load(); report(F); D = "draft" if A.draft else "frames"; os.makedirs(D, exist_ok=True); sel = [int(x) - 1 for x in (A.shots or "").split(",") if x]; n = round(F["dur"] * FPS); I = [i for i in range(n) if (not sel or any(F["shots"][k]["a"] <= i / FPS + .002 < F["shots"][k]["b"] for k in sel)) and (A.a is None or i / FPS >= A.a) and (A.b is None or i / FPS < A.b)]
    if A.draft: I = [i for i in I if i % 5 == 0]
    neu = bool(A.draft or sel or A.all or A.a is not None or A.b is not None); alt = [i for i in I if os.path.exists(f"frames/{i:05d}.jpg")]
    if not neu and alt and os.path.getmtime(f"frames/{alt[0]:05d}.jpg") < max(os.path.getmtime("scene.lua"), os.path.getmtime("plan.json")): print("! scene or voice changed after some frames were filmed. Old frames are kept; film changed shots with --shots N or everything with --all")
    if not neu: I = [i for i in I if i not in set(alt)]
    from concurrent.futures import ThreadPoolExecutor; ex = ThreadPoolExecutor(3); t0 = time.time(); last = None; W, H = size(F)
    from PIL import Image
    def leg(i, im): im.resize((W, H), Image.LANCZOS).save(f"{D}/{i:05d}.tmp", "JPEG", quality=94, subsampling=0); os.replace(f"{D}/{i:05d}.tmp", f"{D}/{i:05d}.jpg")
    J = []
    for k, i in enumerate(I):
        t = i / FPS + .002; S = next((j for j, S in enumerate(F["shots"]) if S["a"] <= t < S["b"]), len(F["shots"]) - 1); J.append(ex.submit(leg, i, snap(F, t, .8 if S != last else 0))); last = S
        if k % 150 == 149: v = (time.time() - t0) / (k + 1); print(f"{k + 1}/{len(I)}  {v:.2f} s per frame, about {(len(I) - k - 1) * v / 60:.1f} min left", flush=True)
    [j.result() for j in J]; print(f"filmed {len(I)} frames in {(time.time() - t0) / 60:.1f} min")
# ---------------------------------------------------------------- sound + captions + film
def sound():
    import numpy as np, sound as K, soundfile_free as wav; F = json.load(open("film.json")); P = json.load(open("plan.json")); SR = 44100; N = int(F["dur"] * SR) + 1; vo = np.zeros(N); fx = np.zeros(N); mu = np.zeros((N, 2)); am = np.zeros(N)
    def add(z, t, x, g=1.):
        i = max(0, int(t * SR)); x = x[:max(0, N - i)]; z[i:i + len(x)] += x * g
    for l in P["lines"]: x = pcm(l["file"])[int(l["cut"][0] * SR):int(l["cut"][1] * SR)]; e = np.sqrt(np.mean(x[np.abs(x) > .02] ** 2)) if (np.abs(x) > .02).any() else .1; w = int(.012 * SR); x[:w] *= np.linspace(0, 1, w); x[-w:] *= np.linspace(1, 0, w); add(vo, l["a"], K.f(x, 70), .135 / e)
    for t, n, g in F["sounds"]:
        if os.path.exists(os.path.join("sfx", n)): add(fx, t, pcm(os.path.join("sfx", n)), g); continue
        if n not in K.SFX: sys.exit(f"unknown sound '{n}'. Sounds: " + ", ".join(sorted(K.SFX)) + "   (or put your own file into sfx/)")
        x = K.SFX[n](); add(fx, t, x / max(1e-6, np.abs(x).max()), .30 * g)
    ind = {S["place"]: S["indoor"] for S in F["shots"]}; [add(fx, t, K.SFX["step_in" if ind.get(p) else "step"](), .55) for t, _, p in F["steps"]]
    for S in F["shots"]:
        if S.get("trans") in ("whip", "zoom") and S["a"] > .1: x = K.SFX["whoosh"](); add(fx, S["a"] - .2, x / np.abs(x).max(), .22)
    i = 0
    while i < len(F["shots"]):
        j = i
        while j + 1 < len(F["shots"]) and F["shots"][j + 1]["place"] == F["shots"][i]["place"] and F["shots"][j + 1]["light"] == F["shots"][i]["light"]: j += 1
        a, b, S = F["shots"][i]["a"], F["shots"][j]["b"], F["shots"][i]; x = K.ambience(S["kind"], b - a, "night" in S["light"]); w = min(len(x) // 2, int(.12 * SR)); x[:w] *= np.linspace(0, 1, w); x[-w:] *= np.linspace(1, 0, w); add(am, a, x, 1.); i = j + 1
    M = F["music"]
    for k, (t, st, g) in enumerate(M):
        e = M[k + 1][0] if k + 1 < len(M) else F["dur"]
        if st in ("none", "stop") or e - t < .3: continue
        if st not in K.CH: sys.exit(f"unknown music '{st}'. Music: " + ", ".join(K.CH) + ", none")
        x = K.music(st, e - t); a = int(t * SR); x = x[:N - a]; mu[a:a + len(x)] += x * g
    # only speech, sound and picture matter: music sits under the voice and ducks further while somebody speaks
    v = np.sqrt(np.mean(vo[np.abs(vo) > .01] ** 2)); m = np.sqrt(np.mean(mu[np.abs(mu).max(1) > 1e-4] ** 2)) if np.abs(mu).max() > 1e-4 else 1; mu *= .30 * v / m; mu *= K.band(vo)[:, None]; z = np.stack([vo + fx + am] * 2, 1) + mu; w = int(.35 * SR); z[-w:] *= np.linspace(1, 0, w)[:, None]
    pk = np.abs(z).max(); wav.write("_roh.wav", z / max(1, pk), SR); q = subprocess.run(["ffmpeg", "-hide_banner", "-i", "_roh.wav", "-af", "loudnorm=I=-14:TP=-1.5:LRA=11:print_format=json", "-f", "null", "-"], capture_output=True, text=True).stderr; q = json.loads(q[q.rindex("{"):q.rindex("}") + 1])
    gain = -14 - float(q["input_i"]); subprocess.check_call(["ffmpeg", "-v", "error", "-y", "-i", "_roh.wav", "-af", f"volume={gain:.2f}dB,alimiter=limit=0.82:level=false:attack=2:release=60", "-ar", "48000", "sound.wav"]); os.remove("_roh.wav"); print(f"sound.wav   (gain {gain:+.1f} dB)")
def words(P):
    L = [w for l in P["lines"] for w in l["words"]]; return [(w["a"] - .03, (L[i + 1]["a"] - .03 if i + 1 < len(L) and L[i + 1]["a"] - w["b"] < .35 else w["b"] + .15), w["w"].rstrip(".,").strip('"')) for i, w in enumerate(L)]
def cap(im, t, F, U, W, H):
    """the caption word of this moment"""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter; C = F["captions"] if isinstance(F["captions"], dict) else {}; hoch = H > W
    if C.get("off"): return im
    S = next((S for S in F["shots"] if S["a"] <= t < S["b"]), F["shots"][-1]); y = int(H * (S.get("cap") or C.get("y", .715 if hoch else .88))); g0 = C.get("size", 84 if hoch else 62)
    for b, e, w in U:
        if b <= t < e:
            s = 1 + .10 * max(0, 1 - (t - b) / .09); w = w.upper() if C.get("upper") else w; f = ImageFont.truetype(os.path.join(ROOT, "assets", "font", "Nunito.ttf"), round(g0 * s)); f.set_variation_by_axes([900])
            while f.getlength(w) > W * .9: g0 -= 6; f = ImageFont.truetype(os.path.join(ROOT, "assets", "font", "Nunito.ttf"), round(g0 * s)); f.set_variation_by_axes([900])
            m = Image.new("L", (W, 260), 0); ImageDraw.Draw(m).text((W / 2, 130), w, font=f, fill=255, anchor="mm", stroke_width=5, stroke_fill=255); sch = m.filter(ImageFilter.GaussianBlur(9)).point(lambda v: min(255, int(v * 1.25))); im.paste((8, 8, 14), (0, y - 125), sch); im.paste((10, 10, 16), (0, y - 130), m); ImageDraw.Draw(im).text((W / 2, y), w, font=f, fill=C.get("color", "white"), anchor="mm"); break
    return im
def _bild(a):
    from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageEnhance; import numpy as np; i, F, U, W, H = a; t = i / FPS + .002; p = f"{F['dir']}/{F['src'][i]:05d}.jpg"; im = Image.open(p).convert("RGB"); im = im if im.size == (W, H) else im.resize((W, H), Image.LANCZOS); C = F["captions"] if isinstance(F["captions"], dict) else {}; hoch = H > W
    im = ImageEnhance.Contrast(im.filter(ImageFilter.UnsharpMask(2.0, 60, 2))).enhance(1.03)
    for S in F["shots"][1:]:
        d = t - S["a"]
        if S.get("trans") == "whip" and -.10 < d < .13:       # fast smear across the cut
            k = int((1 - abs(d - .015) / .125) * 9) * (W // 70) + 1; x = np.asarray(im, np.float32); c = np.cumsum(np.pad(x, ((0, 0), (k, k), (0, 0)), "edge"), 1); im = Image.fromarray(((c[:, 2 * k:] - c[:, :-2 * k]) / (2 * k)).clip(0, 255).astype(np.uint8)).resize((W, H))
        if S.get("trans") == "zoom" and -.12 < d < .14:       # rushes into the picture, across the cut
            k = (1 - abs(d - .01) / .13) * .34; x = np.zeros((H, W, 3), np.float32)
            for q in np.linspace(0, k, 7): w, h = W * (1 - q), H * (1 - q); x += np.asarray(im.resize((W, H), Image.BILINEAR, ((W - w) / 2, (H - h) / 2, (W + w) / 2, (H + h) / 2)), np.float32)
            im = Image.fromarray((x / 7).clip(0, 255).astype(np.uint8))
        if S.get("trans") == "fade" and -.3 < d < .3: im = ImageEnhance.Brightness(im).enhance(min(1, abs(d) / .3))
        if S.get("trans") == "flash" and 0 <= d < .2: im = Image.blend(im, Image.new("RGB", im.size, "white"), .85 * (1 - d / .2))
    S = next((S for S in F["shots"] if S["a"] <= t < S["b"]), F["shots"][-1]); lk = S.get("filter") or F.get("filter")
    if lk and lk != "none" and PLUS: im = PLUS.grade(im, lk, i)
    return cap(im, t, F, U, W, H).tobytes()
def finish():
    F = json.load(open("film.json")); P = json.load(open("plan.json")); n = round(F["dur"] * FPS); D = F["dir"] = "draft" if A.draft else "frames"; da = [i for i in range(n) if os.path.exists(f"{D}/{i:05d}.jpg")]; fehlt = sorted(set(range(n)) - set(da)); F["src"] = list(range(n))
    if da and not A.draft:
        ti = os.path.getmtime(scene()); al = [i for i in da if os.path.getmtime(f"{D}/{i:05d}.jpg") < ti]
        if al: print(f"! older than {scene()}: the pictures of shot " + ", ".join(str(k + 1) for k, S in enumerate(F["shots"]) if any(S["a"] <= i / FPS + .002 < S["b"] for i in al)) + ". Only changed sound, music or captions? Then all is well. Changed the picture of one? Then: render --shots N, and finish again")
    if fehlt and A.draft and len(da) >= n // 5 and max(b - a for a, b in zip(da, da[1:] + [n])) <= 6: import bisect; F["src"] = [da[max(0, bisect.bisect_right(da, i) - 1)] for i in range(n)]; print("draft: only", len(da), "of", n, "frames are filmed, the preview stutters"); fehlt = []
    if fehlt: sys.exit(f"{len(fehlt)} frames are missing (first at {fehlt[0] / FPS:.1f} s). Run: bf.py render" + (" --draft" if A.draft else "   (only want a preview? render --draft, finish --draft)"))
    sound(); from multiprocessing import Pool; W, H = size(F); o = os.path.basename(os.getcwd()) + ("_draft" if A.draft else "") + ".mp4"; t0 = time.time()
    p = subprocess.Popen(["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-i", "sound.wav", "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-c:a", "aac", "-b:a", "256k", "-shortest", "-movflags", "+faststart", o], stdin=subprocess.PIPE)
    with Pool(max(2, min(4, (os.cpu_count() or 4) - 2))) as q: [p.stdin.write(b) for b in q.imap(_bild, ((i, F, words(P), W, H) for i in range(n)), 4)]
    p.stdin.close(); p.wait() and sys.exit("ffmpeg could not write the film, see the message above"); print(f"{os.path.abspath(o)}   (put together in {time.time() - t0:.0f} s)"); check(o, F, P)
def check(o, F, P):
    i = json.loads(subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", o], capture_output=True, text=True).stdout); v = next(s for s in i["streams"] if s["codec_type"] == "video"); d = float(i["format"]["duration"]); e = subprocess.run(["ffmpeg", "-hide_banner", "-i", o, "-vf", "scale=270:-2,blackdetect=d=0.15:pix_th=0.05,freezedetect=n=0.0006:d=0.6", "-af", "ebur128=peak=true", "-f", "null", "-"], capture_output=True, text=True).stderr; I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1]); pk = float(re.findall(r"Peak:\s+(-?[\d.]+) dBFS", e)[-1])
    ok = lambda b: "ok   " if b else "FIX  "; print(ok(abs(d - F["dur"]) < .2), f"length {d:.1f} s, {v['width']}x{v['height']}, {os.path.getsize(o) / 1e6:.1f} MB"); print(ok(abs(I + 14) < 1.2 and pk < -.5), f"loudness {I:.1f} LUFS, peak {pk:.1f} dB"); print(ok("black_start" not in e), "no black pictures"); print(ok("freeze_start" not in e), "nothing stands still" if "freeze_start" not in e else "picture stands still at " + ", ".join(re.findall(r"freeze_start: ([\d.]+)", e)) + " s"); print(ok(not F["warnings"] or not any(S["bad"] for S in F["shots"])), "speakers visible")
    try: from rate import verdict; [print("ok   " if g else "WEAK ", t) for g, t in verdict(o, len(F["shots"])) if not A.draft or not re.match("motion|moving|picture detail", t)]; A.draft and print("note  movement is only judged in the finished film, a draft has too few pictures for it")
    except ImportError: pass
    r = worker(dict(words=[o], whisper_dir=CFG.get("model_dir") or None)) if CFG.get("voice_python") else None
    if r and o in r: import difflib; nm = lambda w: re.sub(r"[^\w]", "", w.lower()); a = [nm(w["w"]) for l in P["lines"] for w in l["words"]]; b = [nm(w[0]) for w in hoeren(r[o])]; mb = difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks(); ge = {k for x in mb for k in range(x.a, x.a + x.size)}; fe = [x for i, x in enumerate(a) if i not in ge]; h = sum(x.size for x in difflib.SequenceMatcher(None, a, b, autojunk=False).get_matching_blocks()); print(ok(h >= .85 * len(a)), f"{h} of {len(a)} words understood in the finished mix" + (f" (not: {', '.join(fe[:8])}. Names and odd spellings do not matter; otherwise listen there: music lower or say it again)" if fe else ""))
def avatar():
    """the user's own Roblox character -> block body with their hair, skin, shirt, trousers"""
    if not A.rest or not re.fullmatch(r"\w{3,20}", A.rest[0]): sys.exit("avatar ROBLOXNAME [cast name]")
    n = re.sub(r"\W", "", (A.rest[1] if len(A.rest) > 1 else "me").lower())
    try: r = json.loads(studio().lua('''local P=game:GetService("Players") local id=P:GetUserIdFromNameAsync("%s") local d=P:GetHumanoidDescriptionFromUserId(id) local m=P:CreateHumanoidModelFromDescription(d,Enum.HumanoidRigType.R6) local s,p=m:FindFirstChildOfClass("Shirt"),m:FindFirstChildOfClass("Pants") local o={skin="#"..d.HeadColor:ToHex(),hair=tonumber(d.HairAccessory:match("%%d+")),shirt=s and s.ShirtTemplate or "",pants=p and p.PantsTemplate or ""} m:Destroy() return game:GetService("HttpService"):JSONEncode(o)''' % A.rest[0]))
    except RuntimeError as e: sys.exit("Roblox does not know this name or did not answer: " + str(e)[-160:])
    g = A.body == "girl6"; r["shirt"], r["pants"] = (x.strip() or None for x in (r["shirt"], r["pants"])); fehlt = [t for k, t in (("hair", "hair"), ("shirt", "a classic shirt (3D clothes do not fit a block body)"), ("pants", "classic trousers")) if not r.get(k)]
    print(f'{n} = {{ type="{"girl" if g else "boy"}", skin="{r["skin"]}"' + (f', hair="{r["hair"]}"' if r.get("hair") else "") + "".join(f', {k}="{r[k]}"' for k in ("shirt", "pants") if r[k]) + " }")
    if PLUS: os.makedirs("looks", exist_ok=True); json.dump(dict(body="girl6" if g else "boy", skin=r["skin"], face="toongirl_calm" if g else "toon_calm", hair=r.get("hair"), hairColor=None, top=r["shirt"], topColor=None, bottom=r["pants"], bottomColor=None), open(f"looks/{n}.json", "w"), indent=1); print(f'saved: looks/{n}.json, in scene.lua  {n} = {{ look="{n}" }}')
    print("the standard face and block body are put on it" + (" (girl: add --body girl6)" if not g else "") + ("" if not fehlt else ". Not found on this character: " + ", ".join(fehlt) + ". Choose something close"))
def blendfile():
    if not blend.here(): sys.exit("blend needs a video made for Blender (scene.py): bf.py new NAME --blender")
    o = os.path.abspath(os.path.basename(os.getcwd()) + ".blend"); bl("blend", out=o); print(o, "  open it in Blender: Numpad 0 = through the camera, space = play. Cuts are the markers in the timeline")
def gallery():
    if blend.here():
        J = built(); from re import findall; N = sorted({*findall(r'\["(\w+)"\]=', luafile("mesh_index")), *J.get("index", {})}); q = " ".join(A.rest).lower(); return shelf([n for n in N if q in n.lower() and not re.search("Hills|GrassF|ForestFloor|Floor", n)] or sys.exit(f"no model contains '{q}'. Build it yourself: bf.py model"), "gallery" + ("_" + re.sub(r"\W+", "_", q) if q else "") + ".jpg")
    boot(); s = studio(); q = " ".join(A.rest).lower(); models(s); N = json.loads(s.lua('local n={} for k in _G.BF.INDEX do table.insert(n,k) end table.sort(n) return game:GetService("HttpService"):JSONEncode(n)')); N = [n for n in N if q in n.lower() and not re.search("Hills|GrassF|ForestFloor|Floor", n)]
    if not N: sys.exit(f"no model contains '{q}'. Build it yourself: bf.py model")
    shelf(N, "gallery" + ("_" + re.sub(r"\W+", "_", q) if q else "") + ".jpg")
def shelf(N, g):
    """every model in its own tile, as big as it fits, with its size in studs (a person is 5 high)"""
    from PIL import Image, ImageDraw, ImageFont
    if blend.here(): import tempfile; T = tempfile.mkdtemp(prefix="blockfilm_"); G = blend.run(CFG, "shelf", names=N, dir=T)["sizes"]
    else: s = studio(); s.lua('''local BF=_G.BF BF.stage:ClearAllChildren() BF.place=nil local f=Instance.new("Folder") f.Parent=BF.stage BF.built={g={f=f,lamps={},glow={},fill={},spots={},key="g"}} BF.go("g") BF.light("day") local L=game:GetService("Lighting") L.GeographicLatitude=62 L.ClockTime=13.5 BF._lit=nil BF.here=f BF.dof.Enabled=false BF.part(BF.V(2000,1,2000),BF.CF(0,-.5,0),BF.C(150,170,140)) return 1''')
    n = min(6, max(len(N), 2)) if len(N) < 25 else 9; w, h = 1800 // n, 1800 // n + 24; f = ImageFont.truetype(os.path.join(ROOT, "assets", "font", "Nunito.ttf"), 20 if n < 7 else 15); o = Image.new("RGB", (n * w, -(-len(N) // n) * h), "#1b1b24"); d = ImageDraw.Draw(o)
    for i, k in enumerate(N):
        if blend.here(): r = G[i]; im = Image.open(f"{T}/{i:05d}.jpg").convert("RGB")
        else: r = s.lua('''local BF=_G.BF if _G.BF_TILE then _G.BF_TILE:Destroy() end local m=BF.put("%s",BF.CF(0,0,0),{}) _G.BF_TILE=m local a,b=Vector3.one*1e9,Vector3.one*-1e9 for _,p in m:GetDescendants() do if p:IsA("BasePart") then local e=p.Size/2 a=a:Min(p.Position-e) b=b:Max(p.Position+e) end end local g=b-a local mi=(a+b)/2 m:PivotTo(BF.CF(-mi.X,(g.Y<.5 and .12 or 0)-a.Y,-mi.Z)) mi=BF.V(0,g.Y/2,0) local c=workspace.CurrentCamera c.CameraType=Enum.CameraType.Scriptable c.FieldOfView=24 local di=math.max(g.Y,(g.X^2+g.Z^2)^.5,.3)*2.9 BF.camcf=CFrame.lookAt(mi+BF.V(-.45,.36,.82).Unit*di,mi) c.CFrame=BF.camcf task.wait(%s) return ("%%.1f x %%.1f x %%.1f"):format(g.X,g.Y,g.Z)''' % (k, "1.2" if not i else ".25")); im = s.shot().convert("RGB")
        W, H = im.size; q = min(W, H); im = im.crop(((W - q) // 2, (H - q) // 2, (W + q) // 2, (H + q) // 2)).resize((w - 3, w - 3), Image.LANCZOS); o.paste(im, (i % n * w, i // n * h)); d.text((i % n * w + 5, i // n * h + w - 3), k, font=f, fill="white"); d.text((i % n * w + 5, i // n * h + 2), str(r), font=f, fill="white", stroke_width=2, stroke_fill="#1b1b24")
    shutil.rmtree(T, ignore_errors=True) if blend.here() else s.lua("if _G.BF_TILE then _G.BF_TILE:Destroy() _G.BF_TILE=nil end _G.BF.here=nil return 1"); o.save(g, quality=90); print("look at", os.path.abspath(g), "  (size in studs: wide x high x deep, a person is 5 high)")
def main():
    global A; p = argparse.ArgumentParser(usage=(__doc__ + (PLUS.HELP if PLUS else "")).replace("%", "%%")); p.add_argument("cmd", nargs="?", default="help"); p.add_argument("rest", nargs="*"); p.add_argument("--dir"); p.add_argument("--studio"); p.add_argument("--shots"); p.add_argument("--from", dest="a", type=float); p.add_argument("--to", dest="b", type=float); p.add_argument("--all", action="store_true"); p.add_argument("--chaos", type=float, help=argparse.SUPPRESS); p.add_argument("--style", help=argparse.SUPPRESS); p.add_argument("--hair", help=argparse.SUPPRESS); p.add_argument("--body", help=argparse.SUPPRESS); p.add_argument("--objects", action="store_true", help=argparse.SUPPRESS); p.add_argument("--seed", type=int, help=argparse.SUPPRESS); p.add_argument("--pick", type=int, help=argparse.SUPPRESS); p.add_argument("--draft", action="store_true"); p.add_argument("--voice", action="store_true"); p.add_argument("--install", action="store_true"); p.add_argument("--engine"); p.add_argument("--blender", action="store_true"); p.add_argument("--voice-python", dest="voice_python"); p.add_argument("--model-dir", dest="model_dir"); A = p.parse_args()
    if A.dir: os.chdir(A.dir)
    c = A.cmd
    if c in ("voice", "sheet", "render", "finish", "sound", "world", "strip", "cast", "blend") and not os.path.exists("story.txt"): sys.exit("This is not a video folder (no story.txt). Use --dir FOLDER or: bf.py new NAME")
    if c == "outfit": from outfit import make; os.makedirs("art", exist_ok=True); make(f"art/{A.rest[0]}.png", *A.rest[1:]); print(f'use it in scene.py:  shirt="{A.rest[0]}"' if blend.here() else f'use it in scene.lua:  shirt="rbxasset://blockfilm/art/{A.rest[0]}.png"')
    elif c == "lua": x = A.rest[0]; print(studio().lua("local BF=_G.BF local V,CF,C,A=BF.V,BF.CF,BF.C,BF.A " + (open(x, encoding="utf8").read() if os.path.exists(x) else x)))
    elif c == "close": boot() if studio().lua("return _G.BF and 1 or 0") in ("0", 0) else 0; print(studio().lua("return _G.BF.close()"))
    elif PLUS and c in PLUS.COMMANDS: PLUS.run(c, A, ROOT)
    elif c == "me":
        M = CFG.setdefault("me", {}); [M.update({k: v}) if v else M.pop(k, None) for k, _, v in (x.partition("=") for x in A.rest)]; A.rest and save_cfg()
        print("\n".join(f"{k} = {v}" for k, v in M.items()) or "nothing saved yet: ask the style questions of references/start.md, then  me " + "look=\"warm, funny\" format=9:16")
    elif c == "avatar": avatar()
    elif c in ("setup", "new", "voice", "sheet", "render", "finish", "sound", "gallery", "model", "strip", "cast"): globals()[c]()
    elif c == "world": world_look()
    elif c == "blend": blendfile()
    else: print(__doc__ + (PLUS.HELP if PLUS else ""))
if __name__ == "__main__": main()
