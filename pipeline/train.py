"""Influencer Intel: a low / middle / high view estimate for a creator's next posts."""
import json, pickle
from datetime import date

import lightgbm as lgb
import numpy as np
import polars as pl

from .features import CATS, FULL, RAW, STRICT, matrix, split

QS = (0.1, 0.5, 0.9)
PARAMS = dict(objective="quantile", learning_rate=0.05, num_leaves=47, min_data_in_leaf=150, feature_fraction=0.7,
              bagging_fraction=0.7, bagging_freq=1, lambda_l2=5.0, cat_smooth=50, max_bin=127, num_threads=6, seed=11,
              deterministic=True, force_row_wise=True, verbosity=-1)
SETS = {"strict": STRICT, "full": FULL}


def fit(train, cal, cols):
    x, cats = matrix(train, cols)
    y, days = train["y"].to_numpy(), train["day"].to_numpy()
    late = days >= np.datetime64(date(2019, 4, 15))
    ci = [cols.index(c) for c in CATS]
    models = {}
    for q in QS:
        p = PARAMS | {"alpha": q}
        a = lgb.Dataset(x[~late], y[~late], categorical_feature=ci, params=p)
        b = lgb.Dataset(x[late], y[late], reference=a, params=p)
        probe = lgb.train(p, a, 900, valid_sets=[b], callbacks=[lgb.early_stopping(40, verbose=False)])
        # The tree count is chosen on the latest weeks, then all training rows are used.
        models[q] = lgb.train(p, lgb.Dataset(x, y, categorical_feature=ci, params=p), max(50, probe.best_iteration))
    m = {"models": models, "cats": cats, "cols": cols, "shift": (0.0, 0.0, 0.0)}
    lo, mid, hi = predict(m, cal)
    yc = cal["y"].to_numpy()
    # Conformal step: move each line by what June shows is needed.
    m["shift"] = (float(np.quantile(yc - lo, 0.1)), float(np.median(yc - mid)), float(np.quantile(yc - hi, 0.9)))
    return m


def predict(m, df):
    x, _ = matrix(df, m["cols"], m["cats"])
    p = np.sort(np.column_stack([m["models"][q].predict(x) for q in QS]), axis=1) + np.array(m["shift"])
    return np.sort(p, axis=1).T


def main():
    train, cal, test = split(pl.read_parquet(RAW / "rows.parquet"))
    print("rows: train", train.height, "calibrate", cal.height, "test", test.height, flush=True)
    for name, cols in SETS.items():
        m = fit(train, cal, cols)
        with open(RAW / f"model_{name}.pkl", "wb") as f:
            pickle.dump(m, f)
        gain = dict(zip(cols, m["models"][0.5].feature_importance("gain")))
        top = sorted(gain, key=gain.get, reverse=True)[:8]
        print(name, "trees", [m["models"][q].num_trees() for q in QS], "shift", np.round(m["shift"], 3), "top", top, flush=True)


if __name__ == "__main__":
    main()
