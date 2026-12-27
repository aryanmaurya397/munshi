"""Place each scene's voice on the timeline, add a quiet whoosh under each transition, write captions."""
import json, wave, numpy as np
from pathlib import Path
O = Path(__file__).parent / "out"; I = json.loads((O / "info.json").read_text()); sr = 24000
n = int(I["dur"] * sr) + 1; y = np.zeros(n)
for s in I["scenes"]:
    with wave.open(str(O / f"voice/{s['name']}.wav")) as w: x = np.frombuffer(w.readframes(w.getnframes()), "<i2") / 32768
    a = int(s["v"] * sr); y[a:a + len(x)] += x
rng = np.random.default_rng(1); m = int(.95 * sr); f = np.fft.rfftfreq(m, 1 / sr)
for s in I["scenes"][:-1]:
    z = np.fft.irfft(np.fft.rfft(rng.normal(size=m)) * np.exp(-((np.log(f + 1) - np.log(700)) / .7) ** 2), m)
    z = z / np.abs(z).max() * np.sin(np.linspace(0, np.pi, m)) ** 2 * .09
    a = int(s["b"] * sr); y[a:a + m] += z
with wave.open(str(O / "mix.wav"), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((np.clip(y, -1, 1) * 32767).astype("<i2").tobytes())
T = lambda t: "%02d:%02d:%02d,%03d" % (t // 3600, t // 60 % 60, t % 60, round(t % 1 * 1000) % 1000)
C = I["caps"]
(O / "captions.srt").write_text("\n".join(f"{i+1}\n{T(c[0][1])} --> {T(min(c[-1][2] + .4, C[i+1][0][1] if i + 1 < len(C) else 1e9))}\n{' '.join(w[0] for w in c)}\n" for i, c in enumerate(C)))
