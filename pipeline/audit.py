"""Campaign Auditor: which creators' numbers are worth checking before paying?

Readable rules plus an Isolation Forest. A flag is a reason to look, never an
accusation; there are no true labels, so it is tested with planted anomalies.
"""
from datetime import timedelta

import numpy as np
import polars as pl
from sklearn.ensemble import IsolationForest

from .sample import TODAY

X = ["jump", "jump_views", "drop", "views_per_sub", "like_rate_z", "spike", "subs_g26"]


def signals(weekly, base, snap=TODAY):
    w = weekly.filter((pl.col("week") < snap) & (pl.col("week") >= snap - timedelta(weeks=26))).sort("channel", "week")
    ch = pl.col("channel")
    w = w.with_columns(
        (pl.col("subs") - pl.col("subs").shift(1).over(ch)).alias("ds"), pl.col("subs").shift(1).over(ch).alias("prev"),
        pl.col("delta_views").clip(0).alias("dv")).with_columns(pl.col("dv").median().over(ch).alias("usual"))
    w = w.with_columns((pl.col("ds") / (pl.col("prev") + 1000)).alias("rel"),
                       ((pl.col("dv") + 100) / (pl.col("usual") + 100)).log().alias("lift"))
    g = w.drop_nulls("rel").group_by("channel").agg(
        pl.col("rel").max().alias("jump"), pl.col("lift").sort_by("rel").last().alias("jump_views"),
        pl.col("rel").min().alias("drop"), pl.col("lift").max().alias("spike"),
        (pl.col("dv").tail(12).mean() + 1).log().alias("lv"), pl.col("subs").last().alias("subs_now"),
        (pl.col("subs").last() / (pl.col("subs").first() + 1000)).log().alias("subs_g26"), pl.len().alias("weeks"))
    g = g.filter(pl.col("weeks") >= 12).with_columns((pl.col("lv") - (pl.col("subs_now") + 1).log()).alias("views_per_sub"))
    g = g.join(base.select("channel", "past_like_rate"), on="channel")
    lr = (pl.col("past_like_rate") + 1e-4).log()
    # A fixed order: the forest draws random rows, so order decides who gets flagged.
    return g.with_columns(((lr - lr.median()) / lr.std()).alias("like_rate_z")).sort("channel")


def judge(s, forest=None):
    """clear / check / hold, with the reasons in plain words."""
    x = s.select(X).fill_nan(0).fill_null(0).to_numpy()
    if forest is None:
        forest = IsolationForest(n_estimators=300, max_samples=512, random_state=11, n_jobs=4).fit(x)
        forest.cut_ = np.quantile(forest.score_samples(x), 0.03)
    odd = forest.score_samples(x) < forest.cut_
    out = []
    for r, o in zip(s.iter_rows(named=True), odd):
        why, strong = [], 0
        if r["jump"] >= 0.15 and r["jump_views"] < 0.25:
            why.append("jump")
            strong += r["jump"] >= 0.4
        if r["drop"] <= -0.05:
            why.append("drop")
            strong += r["drop"] <= -0.2
        if r["views_per_sub"] < -5.5:
            why.append("quiet")
            strong += r["views_per_sub"] < -7
        if r["like_rate_z"] < -3:
            why.append("likes")
        if o and not why:
            why.append("odd")
        status = "clear" if not why else "hold" if strong or len(why) >= 2 else "check"
        out.append({"channel": r["channel"], "trust": status, "why": why})
    return pl.DataFrame(out, schema={"channel": pl.String, "trust": pl.String, "why": pl.List(pl.String)}), forest


def planted(weekly, base, n=300, seed=5):
    """Plant a one-week subscriber jump with no extra views in clear creators; how many are caught?"""
    s = signals(weekly, base)
    v, forest = judge(s)
    clear = v.filter(pl.col("trust") == "clear")["channel"].sort().sample(min(n, (v["trust"] == "clear").sum()), seed=seed)
    res, week = {}, TODAY - timedelta(weeks=9)
    for size in (0.1, 0.2, 0.3, 0.5):
        w = weekly.filter(pl.col("channel").is_in(clear.implode())).with_columns(
            pl.when(pl.col("week") >= week).then(pl.col("subs") * (1 + size)).otherwise(pl.col("subs")).alias("subs"))
        got, _ = judge(signals(w, base), forest)
        res[f"{int(size * 100)}%"] = float((got["trust"] != "clear").mean())
    return res, {k: float((v["trust"] == k).mean()) for k in ("clear", "check", "hold")}
