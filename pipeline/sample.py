"""Turn the raw downloads into two compact tables.

raw/posts.parquet   one row per kept post (2018 on)
raw/weekly.parquet  weekly subscribers and views for the kept channels
Both stay out of git: they contain channel IDs.

python -m pipeline.sample [posts|weekly]
"""
import os, sys, zlib
from multiprocessing import Pool
from datetime import date
from pathlib import Path

import orjson
import polars as pl

from .topics import format_of, sponsored, topic_of

RAW = Path(os.environ.get("MUNSHI_RAW") or Path(__file__).resolve().parent.parent / "raw")
PART_SIZE = 500_000_000
PRE, POST = 150, 40       # posts kept per channel: most recent before "today", random after
TODAY, END = date(2019, 7, 1), date(2019, 10, 1)


def lines(paths):
    """Complete lines of a gzip stream split over files; a cut-off end is fine."""
    d, tail = zlib.decompressobj(31), b""
    for p in paths:
        with open(p, "rb") as f:
            while b := f.read(1 << 20):
                block = tail + d.decompress(b)
                head, sep, tail = block.rpartition(b"\n")
                if sep:
                    yield head


def meta_paths():
    out = []
    for i in range(4):
        p = RAW / f"meta.part{i}"
        if not p.exists():
            break
        out.append(p)
        if p.stat().st_size != PART_SIZE:
            break
    return out


def keep(rows):
    """Newest PRE posts before today, and POST random ones from the test months.

    Taking the first test posts instead would leave frequent uploaders with July only.
    """
    rows.sort(key=lambda r: r["day"])
    a = [r for r in rows if r["day"] < TODAY]
    b = [r for r in rows if TODAY <= r["day"] < END]
    b.sort(key=lambda r: zlib.crc32(r["post"].encode()))
    return a[-PRE:] + b[:POST]


def label_post(r):
    """Topic, format and sponsorship are read from text, only for posts we keep."""
    tags, desc = r.pop("tags"), r.pop("description")
    r["topic"], r["format"], r["sponsored"] = topic_of(r["title"], tags), format_of(r["title"]), sponsored(desc)
    return r


def posts():
    shards, rows, cur, cid, seen, n = [], [], [], None, 0, 0
    pool = Pool(4)

    def flush():
        if rows:
            shards.append(pl.DataFrame(pool.map(label_post, rows, chunksize=500), infer_schema_length=None))
            rows.clear()

    for block in lines(meta_paths()):
        for line in block.split(b"\n"):
            seen += 1
            r = orjson.loads(line)
            if r["channel_id"] != cid:
                rows.extend(keep(cur))
                cur, cid, n = [], r["channel_id"], n + 1
                if len(rows) > 40_000:
                    flush()
            up = r["upload_date"]
            if not up or up < "2018" or r["view_count"] is None or not r["duration"]:
                continue
            title = r["title"] or ""
            cur.append({
                "channel": cid, "post": r["display_id"], "day": date.fromisoformat(up[:10]),
                "crawled": date.fromisoformat(r["crawl_date"][:10]), "views": int(r["view_count"]),
                "likes": r["like_count"], "duration": int(r["duration"]), "category": r["categories"],
                "title": title, "tags": (r["tags"] or "")[:250], "description": (r["description"] or "")[:3000]})
    # The last channel may be cut off mid-way, so it is dropped.
    flush()
    pool.close()
    df = pl.concat(shards)
    df.write_parquet(RAW / "posts.parquet")
    print(f"read {seen:,} posts from {n:,} channels; kept {df.height:,} from {df['channel'].n_unique():,}")


def weekly():
    ids = set(pl.read_parquet(RAW / "posts.parquet", columns=["channel"])["channel"].unique())
    out, header, buf, size = [], None, [], 0

    def parse():
        df = pl.read_csv(b"\n".join([header, *buf]), separator="\t", quote_char=None,
                         columns=["channel", "datetime", "views", "delta_views", "subs", "delta_subs", "videos", "delta_videos"],
                         schema_overrides={k: pl.Float64 for k in ("views", "delta_views", "subs", "delta_subs", "videos", "delta_videos")})
        out.append(df.filter((pl.col("datetime") >= "2017-10") & pl.col("channel").is_in(list(ids)))
                   .with_columns(pl.col("datetime").str.slice(0, 10).str.to_date().alias("week")).drop("datetime"))

    for block in lines([RAW / "df_timeseries_en.tsv.gz"]):
        if header is None:
            header, _, block = block.partition(b"\n")
        buf.append(block)
        size += len(block)
        if size > 60_000_000:
            parse()
            buf, size = [], 0
    if buf:
        parse()
    df = pl.concat(out).sort("channel", "week")
    df.write_parquet(RAW / "weekly.parquet")
    print(f"kept {df.height:,} weekly rows for {df['channel'].n_unique():,} channels, {df['week'].min()} to {df['week'].max()}")


if __name__ == "__main__":
    {"posts": posts, "weekly": weekly}[sys.argv[1]]()
