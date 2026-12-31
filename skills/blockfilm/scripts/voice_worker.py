"""Runs inside the voice Python (kokoro-onnx, faster-whisper). stdin: json job, stdout: json"""
import sys, json, os, subprocess
J = json.load(sys.stdin); out = {}
if J.get("say"):
    from kokoro_onnx import Kokoro; import soundfile as sf
    k = Kokoro(J["model"], J["voices"])
    for x in J["say"]: a, sr = k.create(x["text"], voice=x["voice"], speed=x.get("speed", 1.05), lang=x.get("lang", "en-us")); sf.write(x["out"], a, sr)
if J.get("words"):
    try:
        from faster_whisper import WhisperModel; import numpy as np
        m = WhisperModel(J.get("whisper", "small.en"), device="cpu", compute_type="int8", download_root=J.get("whisper_dir"))
        for f in J["words"]:
            r = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-ar", "16000", "-ac", "1", "-f", "f32le", "-"], capture_output=True).stdout
            out[f] = [[w.word.strip(), float(w.start), float(w.end)] for s in m.transcribe(np.frombuffer(r, np.float32), word_timestamps=True)[0] for w in s.words]
    except Exception as e: out["error"] = str(e)[:300]
print("@@" + json.dumps(out))
