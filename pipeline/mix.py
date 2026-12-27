"""Is the part of the dataset we used like the whole? Compares category and size shares."""
import json

import polars as pl

from .sample import RAW


def mix():
    every = pl.read_csv(RAW / "df_channels_en.tsv.gz", separator="\t", quote_char=None)
    ours = every.join(pl.read_parquet(RAW / "posts.parquet", columns=["channel"]).unique(), on="channel")
    size = pl.when(pl.col("subscribers_cc") < 5e4).then(pl.lit("10k-50k")).when(pl.col("subscribers_cc") < 2.5e5).then(pl.lit("50k-250k")).when(pl.col("subscribers_cc") < 1e6).then(pl.lit("250k-1M")).otherwise(pl.lit("1M+"))
    out = {"creators": ours.height, "of": every.height}
    for name, col in (("category", pl.col("category_cc")), ("size", size)):
        share = lambda d: {r[0]: r[1] / d.height for r in d.group_by(col.alias("k")).len().iter_rows()}
        a, b = share(ours), share(every)
        out[name] = {str(k): [round(100 * a.get(k, 0), 1), round(100 * v, 1)] for k, v in sorted(b.items(), key=lambda x: -x[1])}
        out[f"largest_gap_{name}"] = round(max(abs(x - y) for x, y in out[name].values()), 1)
    return out


if __name__ == "__main__":
    print(json.dumps(mix(), indent=1))
