"""Rows of (creator, planning day, later post), using only what the planning day allows.

Each snapshot is the 1st of a month. Its rows are posts uploaded in the next 92 days,
described by information from before the snapshot, exactly like the live app, which
plans on 1 July 2019. Two feature sets:
  strict  weekly public counts dated before the snapshot, post plan, topic
  full    strict + recorded views and likes of the creator's earlier posts
"Full" is disclosed as weaker evidence: views were recorded once, in Oct-Nov 2019.
"""
from datetime import date, timedelta

import numpy as np
import polars as pl

from .sample import END, RAW, TODAY

HORIZON = 92
SNAPSHOTS = [date(2018, m, 1) for m in range(7, 13)] + [date(2019, m, 1) for m in range(1, 8)]
CATS = ["topic", "format", "category"]
STRICT = CATS + ["ahead", "age", "subs", "subs_g4", "subs_g12", "views4", "views12", "views_g", "videos", "uploads12",
                 "views_per_upload", "life_views_per_video", "views_per_sub", "n_prior", "gap", "own_duration",
                 "topic_share", "sponsored_share", "topic_growth"]
PAST = ["past_mean", "past_median", "past_sd", "past3", "past_topic", "n_topic", "past_like_rate", "past_vs_subs", "past_age"]
FULL = STRICT + PAST
COLS = ["channel", "post", "day", "crawled", "views", "likes", "duration", "category", "topic", "format", "sponsored"]


def load():
    posts = pl.read_parquet(RAW / "posts.parquet", columns=COLS).unique("post").sort("channel", "day", "post")
    posts = posts.with_columns(pl.col("views").cast(pl.Float64).log1p().alias("y"))
    return posts, pl.read_parquet(RAW / "weekly.parquet")


def weekly_at(weekly, snap):
    """Per channel, from weekly rows dated at least a day before the snapshot."""
    w = weekly.filter((pl.col("week") < snap) & (pl.col("week") >= snap - timedelta(weeks=14))).sort("channel", "week")
    ago = lambda n: pl.col("week") >= snap - timedelta(weeks=n)
    g = w.group_by("channel").agg(
        pl.col("week").last().alias("last_week"), pl.col("subs").last(), pl.col("videos").last(),
        pl.col("views").last().alias("life_views"),
        pl.col("subs").filter(~ago(4)).last().alias("s4"), pl.col("subs").first().alias("s12"),
        pl.col("delta_views").filter(ago(4)).mean().alias("v4"), pl.col("delta_views").mean().alias("v12"),
        pl.col("delta_videos").clip(0).sum().alias("uploads12"))
    pos = lambda c: pl.col(c).clip(0).log1p()
    return g.filter(pl.col("last_week") >= snap - timedelta(weeks=4)).select(
        "channel", pos("subs").alias("subs"), (pos("subs") - pos("s4")).alias("subs_g4"),
        (pos("subs") - pos("s12")).alias("subs_g12"), pos("v4").alias("views4"), pos("v12").alias("views12"),
        (pos("v4") - pos("v12")).alias("views_g"), pos("videos").alias("videos"), pos("uploads12").alias("uploads12"),
        (pos("v12") - ((pl.col("uploads12") + 1) / 13).log()).alias("views_per_upload"),
        (pos("life_views") - pos("videos")).alias("life_views_per_video"), (pos("v12") - pos("subs")).alias("views_per_sub"))


def history_at(posts, snap):
    """Creator history from posts uploaded before the snapshot."""
    h = posts.filter(pl.col("day") < snap).with_columns(pl.col("day").rank("ordinal", descending=True).over("channel").alias("r"))
    ten = pl.col("r") <= 10
    base = h.group_by("channel").agg(
        pl.len().clip(0, 40).alias("n_prior"), (pl.lit(snap) - pl.col("day").max()).dt.total_days().alias("gap"),
        pl.col("duration").filter(ten).median().log1p().alias("own_duration"),
        pl.col("sponsored").filter(pl.col("r") <= 40).mean().alias("sponsored_share"),
        pl.col("y").filter(ten).mean().alias("past_mean"), pl.col("y").filter(ten).median().alias("past_median"),
        pl.col("views").filter(ten).mean().alias("recent_average"),
        pl.col("y").filter(ten).std().alias("past_sd"), pl.col("y").filter(pl.col("r") <= 3).mean().alias("past3"),
        (pl.col("likes").fill_null(0).filter(pl.col("r") <= 20).sum() / (pl.col("views").filter(pl.col("r") <= 20).sum() + 1)).alias("past_like_rate"),
        pl.col("day").filter(ten).cast(pl.Int32).mean().alias("_d"))
    base = base.with_columns((pl.lit(date(2019, 11, 1)).cast(pl.Int32) - pl.col("_d")).alias("past_age")).drop("_d")
    top = h.filter(pl.col("r") <= 40).group_by("channel", "topic").agg(
        pl.len().alias("n_topic"), pl.col("y").sort_by("r").head(10).mean().alias("_t"),
        pl.col("format").mode().sort().first().alias("usual_format"))
    top = top.join(base.select("channel", "n_prior", "past_mean"), on="channel").with_columns(
        (pl.col("n_topic") / pl.col("n_prior")).alias("topic_share"),
        # A few posts say little: pull the topic average towards the creator's own.
        ((pl.col("_t") * pl.col("n_topic").clip(0, 10) + 3 * pl.col("past_mean")) / (pl.col("n_topic").clip(0, 10) + 3)).alias("past_topic"))
    return base.filter(pl.col("n_prior") >= 5), top.drop("_t", "n_prior", "past_mean")


def topic_views(weekly, top, snap, back=26, ahead=0):
    """Average weekly log views by topic for a fixed set of creators, weighted by topic share."""
    share = top.filter((pl.col("topic") != "none") & (pl.col("topic_share") >= 0.25)).select("channel", "topic", "topic_share")
    lo, hi = snap - timedelta(weeks=back), snap + timedelta(weeks=ahead)
    w = weekly.filter((pl.col("week") >= lo) & (pl.col("week") < hi)).select(
        "channel", "week", pl.col("delta_views").clip(0).log1p().alias("v")).unique(["channel", "week"])
    full = w.group_by("channel").len().filter(pl.col("len") >= (back + ahead) - 2).select("channel")
    return w.join(full, on="channel").join(share, on="channel").group_by("topic", "week").agg(
        ((pl.col("v") * pl.col("topic_share")).sum() / pl.col("topic_share").sum()).alias("idx"),
        pl.col("channel").n_unique().alias("panel")).with_columns(
        ((pl.col("week") - pl.lit(snap)).dt.total_days() / 7).floor().cast(pl.Int32).alias("w")).sort("topic", "w")


def topic_growth(tv):
    m = lambda a, b: pl.col("idx").filter((pl.col("w") >= a) & (pl.col("w") < b)).mean()
    return tv.group_by("topic").agg((m(-8, 0) - m(-16, -8)).alias("topic_growth"), pl.col("panel").max())


def finish(df, snap):
    return df.with_columns(
        pl.lit(snap).alias("snap"), (pl.col("past_mean") - pl.col("subs")).alias("past_vs_subs"),
        pl.col("n_topic").fill_null(0), pl.col("topic_share").fill_null(0.0),
        pl.col("past_topic").fill_null(pl.col("past_mean")))


def build(per_creator=10):
    posts, weekly = load()
    out = []
    for snap in SNAPSHOTS:
        wk = weekly_at(weekly, snap)
        base, top = history_at(posts, snap)
        growth = topic_growth(topic_views(weekly, top, snap)).drop("panel")
        t = posts.filter((pl.col("day") >= snap) & (pl.col("day") < snap + timedelta(days=HORIZON)) & (pl.col("day") < END))
        # Same number of posts at most per creator, so daily uploaders do not dominate.
        t = t.filter(pl.col("post").hash(3).rank("ordinal").over("channel") <= per_creator)
        t = t.select("channel", "post", "day", "topic", "format", "category", "y",
                     (pl.col("day") - pl.lit(snap)).dt.total_days().alias("ahead"),
                     (pl.col("crawled") - pl.col("day")).dt.total_days().alias("age"))
        t = t.join(wk, on="channel").join(base, on="channel").join(top.drop("usual_format"), on=["channel", "topic"], how="left")
        out.append(finish(t.join(growth, on="topic", how="left"), snap))
    df = pl.concat(out, how="vertical_relaxed").with_columns(pl.col(c).cast(pl.String) for c in CATS)
    df.write_parquet(RAW / "rows.parquet")
    print(df.group_by("snap").agg(pl.len(), pl.col("channel").n_unique()).sort("snap"))
    return df


def split(df):
    """Train on posts to May, calibrate on June, test on July-September. No post is in two sets."""
    june = date(2019, 6, 1)
    train = df.filter(pl.col("day") < june)
    cal = df.filter((pl.col("day") >= june) & (pl.col("day") < TODAY))
    test = df.filter(pl.col("snap") == TODAY)
    return train, cal, test


def matrix(df, cols, cats=None):
    """LightGBM input; category codes come from the training rows."""
    cats = cats or {c: sorted(df[c].drop_nulls().unique().to_list()) for c in CATS}
    x = [df[c].replace_strict({v: i for i, v in enumerate(cats[c])}, default=-1, return_dtype=pl.Float64).to_numpy()
         if c in CATS else df[c].cast(pl.Float64).fill_null(np.nan).to_numpy() for c in cols]
    return np.column_stack(x), cats


if __name__ == "__main__":
    build()
