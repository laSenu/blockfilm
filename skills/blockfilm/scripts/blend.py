"""Runs blender/film.py inside Blender (in the background, no window) for the commands of bf.py."""
import os, sys, json, subprocess, tempfile
HERE = os.path.dirname(os.path.abspath(__file__)); FILM = os.path.join(os.path.dirname(HERE), "blender", "film.py")
def here(): return os.path.exists("scene.py")
def run(cfg, mode, told=None, **job):
    """-> film.json as dict"""
    from pc import blender; b = blender(cfg)
    if not b: sys.exit("Blender was not found. Run: bf.py setup")
    fd, f = tempfile.mkstemp(suffix=".json"); os.close(fd); json.dump(dict(mode=mode, **job), open(f, "w", encoding="utf8")); F = None; err = None; tail = []
    p = subprocess.Popen([b, "-b", "--factory-startup", "--python-exit-code", "3", "--python", FILM, "--", f], stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, encoding="utf8", errors="replace"); ok = False
    try:
        for l in p.stdout:
            l = l.rstrip("\n"); tail = (tail + [l])[-12:]
            if l.startswith("@F"): F = json.load(open("film.json")); told and told(F)
            elif l.startswith("@P "): print(l[3:], flush=True)
            elif l.startswith("@OK"): ok = True
            elif l.startswith("@ERR "): err = l[5:]
    finally: p.poll() is None and p.kill(); p.wait(); os.remove(f)
    if err or not ok: sys.exit(err or "Blender stopped:\n" + "\n".join(tail))
    return F
