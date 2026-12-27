"""Trend Scout: which topics will outgrow the others over the next 8 weeks?

For each topic we take the typical (median) creator's change in weekly views, compared
with the typical topic. The forecast uses the last month's momentum, the last two
months' growth, and what happened in the same weeks a year earlier.

Chosen on snapshots before the planning day only. It is used in plans only if it beat
"no change" there; the result on July-August 2019 is reported either way.
"""
from datetime import timedelta

import numpy as np
import polars as pl

from .features import SNAPSHOTS, history_at, load
from .sample import TODAY

X = ["g4", "g8", "season"]
MIN_PANEL = 15                 # fewer creators than this is not a trend
RIDGE = 0.2


def rows(posts, weekly, snap):
    _, top = history_at(posts, snap)
    main = top.filter((pl.col("topic") != "none") & (pl.col("topic_share") >= 0.25)).select("channel", "topic")
    w = weekly.select("channel", "week", pl.col("delta_views").clip(0).alias("v")).unique(["channel", "week"]).with_columns(
        ((pl.col("week") - pl.lit(snap)).dt.total_days() / 7).floor().alias("w")).filter((pl.col("w") >= -60) & (pl.col("w") < 8))
    m = lambda a, b: (pl.col("v").filter((pl.col("w") >= a) & (pl.col("w") < b)).mean() + 10).log()
    c = w.group_by("channel").agg((m(-4, 0) - m(-8, -4)).alias("g4"), (m(-8, 0) - m(-16, -8)).alias("g8"),
                                  (m(-52, -44) - m(-60, -52)).alias("season"), (m(0, 8) - m(-8, 0)).alias("y"))
    t = main.join(c, on="channel").group_by("topic").agg(pl.col("g4", "g8", "season", "y").median(), pl.len().alias("panel"))
    t = t.filter(pl.col("panel") >= MIN_PANEL).drop_nulls(["g4", "g8"])
    return t.with_columns(*[(pl.col(k) - pl.col(k).median()).alias(k) for k in (*X, "y")], pl.lit(snap).alias("snap")).sort("topic")


def fit(d):
    a = d.select(X).to_numpy()
    return np.linalg.solve(a.T @ a + RIDGE * np.eye(len(X)), a.T @ d["y"].to_numpy())


def run(posts=None, weekly=None):
    if posts is None:
        posts, weekly = load()
    # Only snapshots whose 8 following weeks had ended by the planning day may teach the model.
    past = pl.concat([rows(posts, weekly, s) for s in SNAPSHOTS if s + timedelta(weeks=8) <= TODAY]).drop_nulls(X)
    err = []
    for s in sorted(past["snap"].unique()):
        seen, t = past.filter(pl.col("snap") <= s - timedelta(weeks=8)), past.filter(pl.col("snap") == s)
        if seen.height >= 40:
            err.append((np.abs(t["y"] - t.select(X).to_numpy() @ fit(seen)).mean(), t["y"].abs().mean()))
    use = bool(err and np.mean([e[0] for e in err]) < np.mean([e[1] for e in err]))
    now = rows(posts, weekly, TODAY).with_columns(pl.col("season").fill_null(0))
    guess = now.select(X).to_numpy() @ fit(past) if past.height else np.zeros(now.height)
    t = now.with_columns(pl.Series("guess", guess)).drop_nulls("y")
    score = {"used": use, "topics": t.height, "mae": float((t["y"] - t["guess"]).abs().mean()), "mae_no_change": float(t["y"].abs().mean()),
             "direction_right": float(((t["y"] > 0) == (t["guess"] > 0)).mean()), "earlier_checks": len(err),
             "earlier_wins": sum(bool(a < b) for a, b in err), "earlier_mae": float(np.mean([e[0] for e in err])) if err else None,
             "earlier_no_change": float(np.mean([e[1] for e in err])) if err else None}
    return now.select("topic", "panel", "g8", pl.Series("growth", guess if use else guess * 0)), score


if __name__ == "__main__":
    out, score = run()
    print(out.sort("growth"), score)
