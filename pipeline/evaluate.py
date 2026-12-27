"""The four checks, written to data/results.json. Nothing here feeds back into training."""
import json, pickle
from dataclasses import replace
from pathlib import Path

import numpy as np
import polars as pl

from planner.core import Brief, options, solve

from . import audit
from .candidates import build, creators, reprice
from .mix import mix
from .features import RAW, history_at, load, split
from .sample import END, TODAY
from .topics import label
from .train import predict

OUT = Path(__file__).resolve().parent.parent / "data" / "results.json"
rng = np.random.default_rng(3)


def boot(values, groups, stat=np.mean, n=500):
    """95% interval, resampling whole groups (a creator's posts are not independent)."""
    _, g = np.unique(groups, return_inverse=True)
    order = np.argsort(g, kind="stable")
    parts = np.split(np.asarray(values)[order], np.cumsum(np.bincount(g))[:-1])
    s = [stat(np.concatenate([parts[i] for i in rng.integers(0, len(parts), len(parts))])) for _ in range(n)]
    return [round(float(np.quantile(s, q)), 4) for q in (0.025, 0.975)]


def later_posts():
    _, _, test = split(pl.read_parquet(RAW / "rows.parquet"))
    y, ch = test["y"].to_numpy(), test["channel"].to_numpy()
    preds = {"recent average": np.log1p(test["recent_average"].to_numpy()), "recent median": test["past_median"].to_numpy()}
    out = {"posts": test.height, "creators": test["channel"].n_unique(), "models": {}}
    band = {}
    for v in ("strict", "full"):
        with open(RAW / f"model_{v}.pkl", "rb") as f:
            lo, mid, hi = predict(pickle.load(f), test)
        preds[v], band[v] = mid, (y >= lo) & (y <= hi)
        out["models"][v] = {"width_times": round(float(np.exp(np.median(hi - lo))), 1), "below": round(float((y < lo).mean()), 3), "above": round(float((y > hi).mean()), 3)}
    err = {k: np.abs(y - p) for k, p in preds.items()}
    for k, e in err.items():
        d = out["models"].setdefault(k, {})
        # "times off" of 2 means the typical guess is half or double the real views.
        d.update(mae_log=round(float(e.mean()), 4), typical_times_off=round(float(np.exp(np.median(e))), 3),
                 within_2x=round(float((e < np.log(2)).mean()), 3), bias=round(float(np.mean(y - preds[k])), 3))
    for v in ("strict", "full"):
        d = out["models"][v]
        for b in ("recent average", "recent median"):
            gain = err[b] - err[v]
            d[f"vs {b}"] = {"error_cut": round(float(gain.mean() / err[b].mean()), 4), "ci_log": boot(gain, ch)}
        d["coverage"], d["coverage_ci"] = round(float(band[v].mean()), 4), boot(band[v], ch)
    subs = np.expm1(test["subs"].to_numpy())
    groups = {"size": np.select([subs < 5e4, subs < 2.5e5, subs < 1e6], ["10k-50k", "50k-250k", "250k-1M"], "1M+"),
              "history on topic": np.select([test["n_topic"].to_numpy() == 0, test["n_topic"].to_numpy() < 5], ["none", "1-4 posts"], "5+ posts"),
              "topic": np.array([label(t) for t in test["topic"]])}
    out["groups"] = {g: [{"group": k, "posts": int(m.sum()), "coverage": round(float(band["full"][m].mean()), 3),
                          "mae_log": round(float(err["full"][m].mean()), 3), "mae_recent_average": round(float(err["recent average"][m].mean()), 3),
                          "mae_recent_median": round(float(err["recent median"][m].mean()), 3)}
                         for k in np.unique(v) if (m := v == k).sum() >= 100] for g, v in groups.items()}
    return out


def most_followed(cs, brief):
    """What a manager without predictions might do: biggest accounts first, same rules on money."""
    picks, left = {}, brief.budget
    ranked = sorted((c for c in cs if any(t in c["est"] for t in brief.topics)), key=lambda c: -c["subs"])
    for c in ranked:
        if len(picks) < brief.max_creators and c["price"] <= min(left, brief.budget * 0.35):
            picks[c["code"]] = [c, 1]
            left -= c["price"]
    for _ in range(2):
        for p in picks.values():
            if p[0]["price"] <= left and (p[1] + 1) * p[0]["price"] <= brief.budget * 0.35:
                p[1] += 1
                left -= p[0]["price"]
    return [(c["code"], n) for c, n in picks.values()], brief.budget - left


def plan_check(version="full", only=None):
    df, trend, trend_score, posts = build(version)
    real = posts.filter((pl.col("day") >= TODAY) & (pl.col("day") < END)).group_by("channel", "topic").agg(pl.col("views").mean().alias("real"))
    pool = df.join(real, on=["channel", "topic"]).sort("channel", "topic")      # only creators whose later posts on the topic we can see
    truth = {(r[0], r[1]): r[2] for r in pool.select("channel", "topic", "real").iter_rows()}
    topics = [r["topic"] for r in pool.group_by("topic").len().sort(["len", "topic"], descending=[True, False]).iter_rows(named=True) if r["len"] >= 20]
    scen = {}
    for name, (lv, sl) in {"base prices": (1, .75), "half price": (.5, .75), "double price": (2, .75),
                           "big creators cheaper": (1, .6), "big creators dearer": (1, .9)}.items():
        if only and name != only:
            continue
        p = reprice(pool, lv, sl)
        ours, simple = creators(p), creators(p, est=("recent_average",) * 3)
        rows = []
        for t in topics:
            for budget in (300_000, 1_000_000, 2_500_000):
                b = Brief(budget, (t,))
                earn = lambda picks: sum(n * truth[(c, t)] for c, n in picks)
                a = solve(ours, b)
                m, m_spent = most_followed(ours, b)
                s = solve(simple, b)
                if not a.picks or not m:
                    continue
                rows.append({"topic": t, "budget": budget, "ours": earn([(x.creator["code"], x.posts) for x in a.picks]), "spent": a.spent,
                             "followed": earn(m), "followed_spent": m_spent, "average": earn([(x.creator["code"], x.posts) for x in s.picks]),
                             "average_spent": s.spent, "in_range": a.low, "hi": a.high})
        r = pl.DataFrame(rows)
        lf = np.log(r["ours"].to_numpy() / r["followed"].to_numpy())
        la = np.log(r["ours"].to_numpy() / r["average"].to_numpy())
        g = r["topic"].to_numpy()
        scen[name] = {"briefs": r.height, "typical_views_vs_most_followed": round(float(np.exp(np.median(lf))), 2),
                      "ci": [round(float(np.exp(x)), 2) for x in boot(lf, g, np.median)], "wins": round(float((lf > 0).mean()), 3),
                      "typical_views_vs_recent_average_planner": round(float(np.exp(np.median(la))), 2),
                      "ci_recent_average": [round(float(np.exp(x)), 2) for x in boot(la, g, np.median)],
                      "wins_recent_average": round(float((la > 0).mean()), 3),
                      "real_total_inside_plan_range": round(float(((r["ours"] >= r["in_range"]) & (r["ours"] <= r["hi"])).mean()), 3),
                      "real_total_below_range": round(float((r["ours"] < r["in_range"]).mean()), 3),
                      "spent": int(r["spent"].mean()), "spent_most_followed": int(r["followed_spent"].mean())}
    return {"topics": len(topics), "pool": pool["channel"].n_unique(), "scenarios": scen}, trend_score


def main():
    res = {"dataset": {"name": "YouNiverse (CC BY 4.0)", "planning_day": str(TODAY), "test_until": str(END)}, "later_posts": later_posts()}
    res["plan"], res["trend"] = plan_check()
    # The same test with a model that never saw view counts recorded after the planning day.
    res["plan"]["strict"] = plan_check("strict", "base prices")[0]["scenarios"]["base prices"]
    res["sample"] = mix()
    posts, weekly = load()
    caught, share = audit.planted(weekly, history_at(posts, TODAY)[0])
    res["audit"] = {"planted_jump_caught": caught, "shares": share}
    if OUT.exists() and "llm_baseline" in (old := json.loads(OUT.read_text())):
        res["llm_baseline"] = old["llm_baseline"]
    OUT.write_text(json.dumps(res, indent=1))
    print(json.dumps({k: (v if k != "later_posts" else {**v, "groups": {g: x for g, x in v["groups"].items() if g != "topic"}}) for k, v in res.items()}, indent=1))


if __name__ == "__main__":
    main()
