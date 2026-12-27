"""Speak each scene (Kokoro, local) and find when each word is said.

Usage: voice.py [voice_id]. Writes out/voice/<scene>.wav and out/words.json.
Times come from a speech recogniser listening to the audio; words it misses are
placed between their neighbours by length.
"""
import difflib, json, re, sys, wave
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path
import numpy as np, onnxruntime as ort, sherpa_onnx as so
from piper.phonemize_espeak import EspeakPhonemizer
from script import S

D = Path(__file__).parent; M = D / "models"; O = D / "out/voice"
norm = lambda w: re.sub(r"[^a-z0-9]", "", w.lower())


def tokens(text):
    """-> [(caption word, [spoken words])]; a {a b|x y} group stays one caption unit."""
    out = []
    for m in re.finditer(r"\{([^|]+)\|([^}]+)\}(\S*)|(\S+)", text):
        out.append((m[4], [m[4]]) if m[4] else (m[1] + m[3], (m[2] + m[3]).split()))
    return out


def one(job):
    name, text, sid = job
    k = M / "kokoro-int8-en-v0_19"; sr = 24000
    opt = ort.SessionOptions(); opt.intra_op_num_threads = 3
    net = ort.InferenceSession(str(k / "model.int8.onnx"), opt)
    ids = {l.rsplit(" ", 1)[0]: int(l.rsplit(" ", 1)[1]) for l in (k / "tokens.txt").read_text().splitlines()}
    style = np.fromfile(k / "voices.bin", np.float32).reshape(11, -1, 1, 256)[sid]
    esp = EspeakPhonemizer()

    def speak(txt):
        ph = "".join(c for q in esp.phonemize("en-us", txt) for c in q).replace("r", "ɹ")
        n = [ids[c] for c in ph if c in ids]
        names = [i.name for i in net.get_inputs()]
        y = net.run(None, {names[0]: np.array([[0, *n, 0]], np.int64), names[1]: style[len(n)], names[2]: np.array([1.0], np.float32)})[0]
        return np.ravel(y).astype(np.float32)

    toks = tokens(text)
    # One sentence at a time gives steadier pacing and known silences.
    sents, cur = [], []
    for t in toks:
        cur.append(t)
        if re.search(r"[.?!]$", t[0]): sents.append(cur); cur = []
    if cur: sents.append(cur)
    z = M / "sherpa-onnx-zipformer-small-en-2023-06-26-min"
    f = lambda p: str(next(z.glob(p)))
    asr = so.OfflineRecognizer.from_transducer(encoder=f("encoder*int8.onnx"), decoder=f("decoder*[!8].onnx"),
        joiner=f("joiner*int8.onnx"), tokens=str(z / "tokens.txt"), num_threads=2)
    audio, words, t0, hit, tot = [], [], 0.0, 0, 0
    for s in sents:
        x = speak(" ".join(w for _, ws in s for w in ws))
        loud = np.flatnonzero(np.abs(x) > .01); x = x[max(0, loud[0] - sr // 50):loud[-1] + sr // 12]
        st = asr.create_stream(); st.accept_waveform(sr, x); asr.decode_stream(st)
        rw = []
        for tk, ts in zip(st.result.tokens, st.result.timestamps):
            tk = tk.replace("\u2581", " ")
            if tk.startswith(" ") or not rw: rw.append([tk.strip(), ts])
            else: rw[-1][0] += tk
        sp = [norm(w) for _, ws in s for w in ws]
        at = [None] * len(sp)
        for m in difflib.SequenceMatcher(None, sp, [norm(w) for w, _ in rw], False).get_matching_blocks():
            for i in range(m.size): at[m.a + i] = max(0, rw[m.b + i][1] - .04)
        hit += sum(v is not None for v in at); tot += len(at)
        end = len(x) / sr; at[0] = 0.0
        i = 0
        while i < len(at):
            if at[i] is None:
                j = i
                while j < len(at) and at[j] is None: j += 1
                a0, a1 = at[i - 1], at[j] if j < len(at) else end
                L = [len(w) + 2 for w in sp[i - 1:j]]; c = 0
                for q in range(i, j): c += L[q - i]; at[q] = a0 + (a1 - a0) * c / sum(L)
                i = j
            else: i += 1
        i = 0
        for cap, ws in s:
            n = i + len(ws); words.append([cap, round(t0 + at[i], 3), round(t0 + (at[n] if n < len(at) else end), 3)]); i = n
        gap = np.zeros(int(sr * .3), np.float32); audio += [x, gap]; t0 += (len(x) + len(gap)) / sr
    y = np.concatenate(audio[:-1]); y = y / np.abs(y).max() * .8
    with wave.open(str(O / f"{name}.wav"), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr); w.writeframes((y * 32767).astype("<i2").tobytes())
    return dict(name=name, dur=len(y) / sr, words=words, matched=f"{hit}/{tot}")


if __name__ == "__main__":
    O.mkdir(parents=True, exist_ok=True); sid = int(sys.argv[1]) if len(sys.argv) > 1 else 1
    only = sys.argv[2:]; jobs = [(n, t, sid) for n, t in S if not only or n in only]
    with ProcessPoolExecutor(2) as ex: r = list(ex.map(one, jobs))
    f = D / "out/words.json"; old = {x["name"]: x for x in json.loads(f.read_text())} if f.exists() else {}
    old.update({x["name"]: x for x in r}); f.write_text(json.dumps([old[n] for n, _ in S if n in old], ensure_ascii=False, indent=0))
    for x in r: print(x["name"], round(x["dur"], 1), x["matched"])
    print("total", round(sum(x["dur"] for x in r), 1))
