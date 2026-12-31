"""What is on this computer, what is missing, and install it after the user's yes.   bf.py setup [--install] [--voice] [--engine studio|blender|both]"""
import os, sys, glob, shutil, subprocess, importlib.util, re
WIN, MAC = os.name == "nt", sys.platform == "darwin"
WINGET = dict(ffmpeg="Gyan.FFmpeg", studio="Roblox.RobloxStudio", blender="BlenderFoundation.Blender"); BREW = dict(ffmpeg=["ffmpeg"], studio=["--cask", "robloxstudio"], blender=["--cask", "blender"])
WEB = dict(ffmpeg="https://ffmpeg.org/download.html", studio="https://create.roblox.com", blender="https://www.blender.org/download/")
MB = dict(packages=150, ffmpeg=250, studio=500, blender=450, voice=700)
def paths():
    """programs that were installed a moment ago are found without a new terminal"""
    if shutil.which("ffmpeg") and shutil.which("ffprobe"): return
    e = os.path.expandvars; P = [e(r"%LOCALAPPDATA%\Microsoft\WinGet\Links")] + glob.glob(e(r"%LOCALAPPDATA%\Microsoft\WinGet\Packages\Gyan.FFmpeg*\*\bin")) if WIN else ["/opt/homebrew/bin", "/usr/local/bin", os.path.expanduser("~/bin")]
    if WIN:
        import winreg
        for r, k in ((winreg.HKEY_CURRENT_USER, "Environment"), (winreg.HKEY_LOCAL_MACHINE, r"SYSTEM\CurrentControlSet\Control\Session Manager\Environment")):
            try: P += [e(x) for x in winreg.QueryValueEx(winreg.OpenKey(r, k), "Path")[0].split(";") if x]
            except OSError: pass
    have = os.environ.get("PATH", "").split(os.pathsep); os.environ["PATH"] = os.pathsep.join(have + [p for p in P if p not in have and os.path.isdir(p)])
def blender(cfg=None):
    """newest Blender on this computer (path) or None"""
    c = [(cfg or {}).get("blender"), os.environ.get("BLENDER"), shutil.which("blender")]
    for x in c:
        if x and os.path.exists(x): return x
    L = [f for d in {os.environ.get("ProgramFiles", r"C:\Program Files"), os.path.expandvars(r"%LOCALAPPDATA%\Programs")} for f in glob.glob(os.path.join(d, "Blender Foundation", "Blender*", "blender.exe"))] if WIN else glob.glob("/Applications/Blender*.app/Contents/MacOS/Blender") + glob.glob(os.path.expanduser("~/Applications/Blender*.app/Contents/MacOS/Blender"))
    L += glob.glob(r"C:\Program Files (x86)\Steam\steamapps\common\Blender\blender.exe") if WIN else []
    return max(L, key=lambda f: [int(x) for x in re.findall(r"\d+", f)] or [0]) if L else None
def version(f):
    try: m = re.search(r"Blender (\d+)\.(\d+)", subprocess.run([f, "--version"], capture_output=True, text=True, timeout=60).stdout); return (int(m[1]), int(m[2]))
    except Exception: return (0, 0)
def look(cfg):
    paths(); from studio import content_dir; b = blender(cfg); v = version(b) if b else (0, 0); fehlt = [p for m, p in (("numpy", "numpy"), ("PIL", "pillow"), ("scipy", "scipy")) if not importlib.util.find_spec(m)]
    return dict(python=sys.version_info >= (3, 9), packages=not fehlt, ffmpeg=bool(shutil.which("ffmpeg") and shutil.which("ffprobe")), studio=bool(content_dir()), blender=v >= (4, 2), voice=bool(cfg.get("voice_python") and os.path.exists(cfg["voice_python"]))), fehlt, b, v
NAME = dict(python="Python 3.9 or newer", packages="picture and number packages for Python", ffmpeg="ffmpeg (puts sound and picture together)", studio="Roblox Studio", blender="Blender 4.2 or newer", voice="free computer voices")
def wanted(cfg, h):
    """which film studio is used: what the user chose, else what is there"""
    e = cfg.get("engine"); return ["studio", "blender"] if e == "both" else [e] if e else [x for x in ("studio", "blender") if h[x]] or ["studio"]
def setup(A, cfg, save, more):
    if A.engine:
        if A.engine not in ("studio", "blender", "both"): sys.exit("--engine studio | blender | both")
        cfg["engine"] = A.engine; save()
    for k in ("voice_python", "model_dir"):
        if getattr(A, k): cfg[k] = getattr(A, k); save()
    h, fehlt, b, v = look(cfg); E = wanted(cfg, h); must = ["python", "packages", "ffmpeg"] + E; need = [k for k in must if not h[k]]
    if A.install:
        frei = shutil.disk_usage(os.path.expanduser("~")).free / 1e6; gross = sum(MB.get(k, 0) for k in need) * 2 + (1500 if A.voice and not h["voice"] else 0)
        if frei < gross + 1000: sys.exit(f"Only {frei / 1000:.1f} GB are free, about {gross / 1000 + 1:.1f} GB are needed. Ask the user to make room first.")
        for k in need:
            if k == "python": sys.exit("This Python is too old. " + ("winget install -e --id Python.Python.3.12" if WIN else "brew install python") + ", then run setup with the new one.")
            print("installing", NAME[k], "...", flush=True); install(k, fehlt)
        if A.voice and not h["voice"]: more["voice"]()
        importlib.invalidate_caches(); h, fehlt, b, v = look(cfg); need = [k for k in must if not h[k]]
    elif A.voice and not h["voice"] and not need: more["voice"](); h = look(cfg)[0]
    for k in ("python", "packages", "ffmpeg", "studio", "blender", "voice"):
        t = " " + ".".join(map(str, v)) if k == "blender" and b else ""; print("ok     " if h[k] else "MISSING" if k in must else "extra  ", NAME[k] + t, "" if h[k] else f"(about {MB.get(k, 0)} MB)" + ("" if k in must else "  not needed, only if the user wants it"))
    if need:
        print("\nNOT READY. Tell the user now, casually and in their language, what is missing and what it is for, and ask: shall I install all of this right now?")
        if not h["studio"] and not h["blender"]: print("Neither Roblox Studio nor Blender is here: ask which one they want (Roblox Studio = real Roblox avatars and catalog, Blender = softer light, works without a Roblox account).")
        if not h["voice"]: print("Offer the free computer voices in the same question (about 700 MB; not needed if they record their own voice).")
        print("After their yes:  bf.py setup --install" + ("" if h["voice"] else "  [--voice]") + ("" if h["studio"] or h["blender"] else "  --engine studio|blender|both")); sys.exit(1)
    if "blender" in E: cfg["blender"] = b; save(); print("ok      Blender is ready:", b)
    if "studio" in E:
        try: more["studio"]()
        except SystemExit as e:
            if "blender" not in E or cfg.get("engine"): raise
            print("note    Roblox Studio is installed but not ready:", e, "\n        Blender works right now; for Studio the user does that first."); E.remove("studio")
    if not h["voice"]: print("note    no computer voices: the user records the lines (voice/1.mp3, 2.mp3 ...) or, after their yes:  bf.py setup --voice")
    print("SETUP DONE   films are made in: " + " or ".join(dict(studio="Roblox Studio", blender="Blender")[x] for x in E))
def install(k, fehlt):
    if k == "packages":
        c = [sys.executable, "-m", "pip", "install", "-q", *fehlt]
        if subprocess.run(c).returncode and subprocess.run(c + ["--user"]).returncode and subprocess.run(c + ["--user", "--break-system-packages"]).returncode: print("! pip did not work, see the message above")
        import site; site.getusersitepackages() in sys.path or sys.path.append(site.getusersitepackages()); return
    tool = shutil.which("winget") if WIN else shutil.which("brew") or next((x for x in ("/opt/homebrew/bin/brew", "/usr/local/bin/brew") if os.path.exists(x)), None)
    if not tool: print(f"! {'winget' if WIN else 'Homebrew'} is not on this computer. The user downloads it here: {WEB[k]}"); return
    r = subprocess.run([tool, "install", "-e", "--id", WINGET[k], "--source", "winget", "--accept-source-agreements", "--accept-package-agreements", "--silent"] if WIN else [tool, "install", *BREW[k]]).returncode
    if r: print(f"! the installer answered with code {r}. If it is still MISSING below: the user downloads it here: {WEB[k]}")
