"""Talks to Roblox Studio through its built-in MCP server (StudioMCP). No plugin needed."""
import json, os, sys, glob, io, base64, subprocess, threading, queue, time, urllib.request
PORT = int(os.environ.get("BLOCKFILM_BRIDGE", "47811"))
class Studio:
    def __init__(s, name=None):
        s.name = name or os.environ.get("BLOCKFILM_STUDIO"); s.p = None; s.i = 0; s.sid = None
        try: s._http("list_roblox_studios", {}, 6); s.http = True      # a bridge that is already running is shared
        except Exception: s.http = False; s._start()
        s.sid = s._pick()
    def _http(s, n, a, to=600):
        r = urllib.request.Request(f"http://127.0.0.1:{PORT}", json.dumps({"name": n, "arguments": a}).encode(), {"Content-Type": "application/json"}); return json.loads(urllib.request.urlopen(r, timeout=to).read())
    def _start(s):
        c = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\Versions\*\StudioMCP.exe")) + glob.glob("/Applications/RobloxStudio.app/Contents/MacOS/StudioMCP")
        if not c: sys.exit("Roblox Studio with its MCP server was not found. Install or update Roblox Studio.")
        s.p = subprocess.Popen([max(c, key=os.path.getmtime)], stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL); s.q = queue.Queue(); threading.Thread(target=lambda: [s.q.put(l) for l in s.p.stdout], daemon=True).start()
        s._rpc("initialize", {"protocolVersion": "2025-03-26", "capabilities": {}, "clientInfo": {"name": "blockfilm", "version": "1"}}); s._send({"jsonrpc": "2.0", "method": "notifications/initialized"})
    def _send(s, m): s.p.stdin.write((json.dumps(m) + "\n").encode()); s.p.stdin.flush()
    def _rpc(s, m, a, to=600):
        s.i += 1; s._send({"jsonrpc": "2.0", "id": s.i, "method": m, "params": a}); e = time.time() + to
        while time.time() < e:
            try: r = json.loads(s.q.get(timeout=1))
            except queue.Empty:
                if s.p.poll() is not None: raise RuntimeError("StudioMCP stopped")
                continue
            except ValueError: continue
            if r.get("id") == s.i: return r
        raise TimeoutError(m)
    def raw(s, n, a, to=600): return s._http(n, a, to) if s.http else s._rpc("tools/call", {"name": n, "arguments": a}, to)
    def _pick(s):
        L = []
        for k in range(45):
            if k == 6: print("waiting for Roblox Studio to answer ...", flush=True)
            try: L = json.loads(s.raw("list_roblox_studios", {}, 30)["result"]["content"][0]["text"]).get("studios", [])
            except Exception: L = []
            if L: break
            time.sleep(1)
        L = [x for x in L if x.get("name")]
        if s.name: L = [x for x in L if s.name.lower() in x["name"].lower() or s.name == x["id"]]
        if not L: sys.exit("No open place found in Roblox Studio. Open a place (a new Baseplate is fine), then: Assistant window > ... > Settings > MCP Servers > turn on 'Studio as MCP server'.")
        if len(L) > 1: sys.exit("Several places are open: " + ", ".join(x["name"] for x in L) + ". Choose one with --studio NAME")
        s.name = L[0]["name"]; return L[0]["id"]
    def lua(s, code):
        r = s.raw("execute_luau", {"code": code, "datamodel_type": "Edit", "studio_id": s.sid}); q = r.get("result") or {}; t = "".join(c.get("text", "") for c in q.get("content", []))
        if q.get("isError") or "error" in r: raise RuntimeError(t[-1200:] or str(r)[:600])
        t = t.strip()
        if len(t) > 1 and t[0] == '"' and t[-1] == '"':
            try: return json.loads(t)
            except ValueError: return t[1:-1]
        return t
    def shot(s):
        from PIL import Image
        for k in range(8):
            r = s.raw("screen_capture", {"capture_id": "blockfilm", "datamodel_type": "Edit", "studio_id": s.sid}).get("result", {})
            for c in r.get("content", []):
                if c.get("type") == "image":
                    im = Image.open(io.BytesIO(base64.b64decode(c["data"]))).convert("RGB"); lo, hi = im.convert("L").resize((48, 27)).getextrema()
                    if lo < 247: return im
                    if k in (0, 3): unminimize(s.name); print("white picture: Studio is minimised, bringing it back", flush=True)
            time.sleep(.5)
        sys.exit("Studio gives no picture. Is its window minimised? Restore it (it may stay behind other windows).")
def unminimize(name):
    if os.name != "nt": return
    import ctypes; from ctypes import wintypes as w; U = ctypes.windll.user32; U.SetWindowPos.argtypes = [w.HWND, w.HWND, *[ctypes.c_int] * 4, w.UINT]; L = []
    @ctypes.WINFUNCTYPE(w.BOOL, w.HWND, w.LPARAM)
    def f(h, _):
        b = ctypes.create_unicode_buffer(400); U.GetWindowTextW(h, b, 400)
        if b.value.endswith("Roblox Studio") and U.IsIconic(h) and name.split(" ")[0] in b.value: L.append(h)
        return True
    U.EnumWindows(f, 0); [(U.ShowWindow(h, 4), U.SetWindowPos(h, 1, 0, 0, 0, 0, 0x13)) for h in L]; time.sleep(1.5 if L else 0)
def content_dir():
    """content folder of the Studio that is RUNNING (not the newest installed one)"""
    if os.name == "nt":
        try:
            o = subprocess.run(["powershell", "-NoProfile", "-Command", "(Get-Process RobloxStudioBeta -ErrorAction SilentlyContinue).Path"], capture_output=True, text=True, timeout=30).stdout.split("\n"); o = [x.strip() for x in o if x.strip()]
            if o: return [os.path.join(os.path.dirname(x), "content") for x in dict.fromkeys(o)]
        except Exception: pass
        c = glob.glob(os.path.expandvars(r"%LOCALAPPDATA%\Roblox\Versions\*\RobloxStudioBeta.exe")); return [os.path.join(os.path.dirname(max(c, key=os.path.getmtime)), "content")] if c else []
    p = "/Applications/RobloxStudio.app/Contents/Resources/content"; return [p] if os.path.isdir(p) else []
