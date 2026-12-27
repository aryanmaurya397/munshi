"""Small anonymous files for the live app. The code-to-channel map stays in raw/."""
import json
from pathlib import Path

import numpy as np
import polars as pl

from .candidates import build, creators, round2
from .features import RAW
from .sample import END, TODAY
from .topics import KEYS, label

DATA = Path(__file__).resolve().parent.parent / "data"
MOST = 3000


def main():
    df, trend, score, posts = build("full")
    ids = np.array(sorted(df["channel"].unique()))
    # Codes are random, so they reveal nothing about size, order or name.
    ids = np.random.default_rng(29).permutation(ids)[:MOST]
    codes = {c: f"{chr(65 + i % 26)}-{i // 26 + 10:02d}" for i, c in enumerate(ids)}
    df = df.filter(pl.col("channel").is_in(ids.tolist()))
    cs = sorted(creators(df, codes), key=lambda c: c["code"])
    growth = {r["topic"]: {"growth": round(r["growth"], 3), "recent": round(r["g8"], 3), "creators": r["panel"]} for r in trend.iter_rows(named=True)}
    after = posts.filter((pl.col("day") >= TODAY) & (pl.col("day") < END) & pl.col("channel").is_in(ids.tolist())).sort("day", "post")
    reveal = {}
    for (ch, t), g in after.group_by(["channel", "topic"], maintain_order=True):
        if t != "none":
            reveal.setdefault(codes[ch], {})[t] = [round2(v) for v in g["views"].head(3)]
    # Shown, never scored: what creators' next posts got when they did not post on the topic.
    for (ch,), g in after.group_by(["channel"], maintain_order=True):
        reveal.setdefault(codes[ch], {})["any"] = [round2(v) for v in g["views"].head(3)]
    used = {t for c in cs for t in c["est"]}
    DATA.mkdir(exist_ok=True)
    dump = lambda name, x: (DATA / name).write_text(json.dumps(x, separators=(",", ":")))
    dump("creators.json", cs)
    dump("reveal.json", reveal)
    dump("trends.json", {"used": score["used"], "topics": growth})
    dump("topics.json", {k: label(k) for k in KEYS if k in used})
    pl.DataFrame({"code": list(codes.values()), "channel": list(codes)}).write_parquet(RAW / "code_map.parquet")
    text = (DATA / "creators.json").read_text() + (DATA / "reveal.json").read_text()
    assert not any(c in text for c in ids), "a channel ID leaked into the export"
    print(len(cs), "creators;", {p.name: p.stat().st_size // 1024 for p in DATA.glob("*.json")}, "KB")


if __name__ == "__main__":
    main()
