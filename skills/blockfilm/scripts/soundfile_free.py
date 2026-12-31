"""tiny wav writer, so that soundfile is not needed"""
import wave, numpy as np
def write(p, x, sr):
    with wave.open(p, "wb") as w: w.setnchannels(x.shape[1]); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(x, -1, 1) * 32767).astype("<i2").tobytes())
