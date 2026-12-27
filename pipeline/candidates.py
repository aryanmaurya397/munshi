"""Creator x topic estimates as of 1 July 2019, used by both the app and the backtest."""
import math, pickle

import numpy as np
import polars as pl

from . import audit, trends
from .features import CATS, RAW, finish, history_at, load, topic_growth, topic_views, weekly_at
from .prices import price
from .sample import TODAY
from .train import predict

AHEAD, AGE = 45, 90        # a post halfway through the campaign quarter, counted 90 days later


def build(version="full", level=1.0, slope=0.75):
    posts, weekly = load()
    base, top = history_at(posts, TODAY)
    growth = topic_growth(topic_views(weekly, top, TODAY)).drop("panel")
    cat = posts.filter(pl.col("day") < TODAY).group_by("channel").agg(pl.col("category").mode().sort().first())
    df = (top.filter((pl.col("topic") != "none") & (pl.col("n_topic") >= 3)).join(base, on="channel")
          .join(weekly_at(weekly, TODAY), on="channel").join(cat, on="channel").join(growth, on="topic", how="left")
          .rename({"usual_format": "format"}).with_columns(pl.lit(AHEAD).alias("ahead"), pl.lit(AGE).alias("age")))
    df = finish(df, TODAY).with_columns(pl.col(c).cast(pl.String) for c in CATS).sort("channel", "topic")
    with open(RAW / f"model_{version}.pkl", "rb") as f:
        lo, mid, hi = np.expm1(predict(pickle.load(f), df))
    df = df.with_columns(pl.Series("low", lo).clip(1), pl.Series("mid", mid).clip(1), pl.Series("high", hi).clip(1))
    verdict, _ = audit.judge(audit.signals(weekly, base))
    df = df.join(verdict, on="channel").sort("channel", "topic")       # creators without enough weekly history cannot be audited
    trend, trend_score = trends.run(posts, weekly)
    return reprice(df, level, slope), trend, trend_score, posts


def reprice(df, level=1.0, slope=0.75):
    return df.with_columns(pl.Series("price", [price(math.expm1(s), level, slope) for s in df["subs"]]))


def creators(df, codes=None, est=("low", "mid", "high")):
    """The planner's input. Without codes, the channel ID is the key (backtest only)."""
    out = {}
    for r in df.iter_rows(named=True):
        c = out.setdefault(r["channel"], {
            "code": codes[r["channel"]] if codes else r["channel"], "price": r["price"], "trust": r["trust"],
            "why": list(r["why"]), "like_rate": round(r["past_like_rate"], 4), "subs": round2(math.expm1(r["subs"])),
            "recent": round2(r["recent_average"]), "est": {}})
        c["est"][r["topic"]] = {"low": round2(r[est[0]]), "mid": round2(r[est[1]]), "high": round2(r[est[2]]),
                                "fit": round(r["topic_share"], 2), "n": r["n_topic"], "format": r["format"],
                                "lift": round(math.exp(r["past_topic"] - r["past_mean"]) - 1, 2)}
    return list(out.values())


def round2(x):
    """Two significant digits: honest precision, and harder to trace back to a channel."""
    x = max(1, x)
    k = 10 ** max(0, int(math.log10(x)) - 1)
    return int(round(x / k) * k)
