"""Baseline: could a language model guess the views just as well?

The same 300 random later posts (one per creator) go to each language model and to our model.
The language model gets rounded numbers, a category and a topic. It never gets a name, title, ID or link.
"""
import json, os, pickle, threading, time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
import polars as pl

from api.llm import _gemini
from .evaluate import OUT, boot
from .features import RAW, split
from .topics import label
from .train import predict

MODELS = ["gemini-3.5-flash-lite", "gemini-3.5-flash"]      # the one the app uses, and a stronger one that answered reliably on the free tier
N, BATCH = 300, 25
SAVED = RAW / "llm_answers.json"        # answers are kept, so a run stopped by the free limit can carry on
LOCK = threading.Lock()
ASK = """For each YouTube post below, guess how many views it had when it was counted. All numbers are from mid 2019.
Each line has: id | category | topic | subscribers | average views of recent posts | middle views of recent posts | average views of recent posts on this topic | channel views in the last 4 weeks | uploads in the last 12 weeks | days since the previous post | days the post had been online when counted.
Give your best guess, plus a low and a high number so that the real views fall between them 80% of the time.
Reply with JSON only: {"id": [low, guess, high], ...} with one entry for every id, whole numbers.
"""


def short(x):
    return "unknown" if x is None or not np.isfinite(x) else f"{float(f'{max(x, 0):.2g}'):.0f}"


def lines(d):
    e = lambda v: None if v is None else np.expm1(v)
    return [" | ".join([str(i), r["category"] or "unknown", "unknown" if r["topic"] == "none" else label(r["topic"]), short(e(r["subs"])), short(r["recent_average"]),
                        short(e(r["past_median"])), short(e(r["past_topic"])), short(e(r["views4"])), short(e(r["uploads12"])), short(r["gap"]), str(r["age"])])
            for i, r in enumerate(d.iter_rows(named=True))]


def guess(model, rows, key):
    done = json.loads(SAVED.read_text()) if SAVED.exists() else {}
    mine = {int(k): v for k, v in done.get(model, {}).items()}

    def one(start):
        want = range(start, min(start + BATCH, len(rows)))
        if all(i in mine for i in want):
            return {i: mine[i] for i in want}
        for wait in (0, 20, 60):
            time.sleep(wait)
            try:
                got = json.loads(_gemini(ASK + "\n".join(rows[start:start + BATCH]), key, model, 150))
                out = {i: [float(x) for x in got[str(i)]] for i in want}
                if all(len(v) == 3 and min(v) >= 0 for v in out.values()):
                    with LOCK:
                        kept = json.loads(SAVED.read_text()) if SAVED.exists() else {}
                        kept.setdefault(model, {}).update({str(i): v for i, v in out.items()})
                        SAVED.write_text(json.dumps(kept))
                    return out
                why = "bad shape"
            except Exception as e:
                why = f"{type(e).__name__} {getattr(e, 'code', '')}"
            print(model, start, why, flush=True)
        return {}
    with ThreadPoolExecutor(3) as pool:
        return {k: v for part in pool.map(one, range(0, len(rows), BATCH)) for k, v in part.items()}


def main():
    key = os.environ["GEMINI_API_KEY"]
    test = split(pl.read_parquet(RAW / "rows.parquet"))[2]
    d = test.sample(fraction=1, shuffle=True, seed=11).unique("channel", keep="first", maintain_order=True).head(N)
    y, rows = d["y"].to_numpy(), lines(d)
    with open(RAW / "model_full.pkl", "rb") as f:
        lo, mid, hi = predict(pickle.load(f), d)
    others = {"recent average": np.log1p(d["recent_average"].to_numpy()), "recent median": d["past_median"].to_numpy()}
    score = lambda e: {"typical_times_off": round(float(np.exp(np.median(e))), 2), "mae_log": round(float(e.mean()), 3)}
    res = {"asked": N, "models": {}}
    with ThreadPoolExecutor(len(MODELS)) as pool:
        answers = dict(zip(MODELS, pool.map(lambda m: guess(m, rows, key), MODELS)))
    for m, got in answers.items():
        if not got:
            res["models"][m] = {"answered": 0}
            continue
        i = np.array(sorted(got))
        g = np.log1p(np.array([got[k] for k in i]))
        us, them = np.abs(y[i] - mid[i]), np.abs(y[i] - g[:, 1])
        res["models"][m] = {"answered": len(i), "llm": score(them) | {"coverage": round(float(((y[i] >= g[:, 0]) & (y[i] <= g[:, 2])).mean()), 3)},
                            "ours": score(us) | {"coverage": round(float(((y[i] >= lo[i]) & (y[i] <= hi[i])).mean()), 3)},
                            **{k: score(np.abs(y[i] - v[i])) for k, v in others.items()},
                            "we_were_closer": round(float((us < them).mean()), 3), "error_saved_ci_log": boot(them - us, i)}
    print(json.dumps(res, indent=1))
    if any(v["answered"] >= 200 for v in res["models"].values()):
        out = json.loads(OUT.read_text())
        out["llm_baseline"] = res
        OUT.write_text(json.dumps(out, indent=1))


if __name__ == "__main__":
    main()
