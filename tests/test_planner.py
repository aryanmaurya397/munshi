import itertools, random
from dataclasses import replace

import pytest

from planner.core import Brief, alternatives, curve, options, question, schedule, solve, why_not, CHECK_CAP


def make(code, mid, price, trust="clear", topic="skincare", spread=3.0, fit=0.6, like=0.04):
    return {"code": code, "price": price, "subs": 50_000, "trust": trust, "like_rate": like,
            "est": {topic: {"low": mid / spread, "mid": mid, "high": mid * spread, "fit": fit}}}


def world(n=60, seed=1):
    r = random.Random(seed)
    return [make(f"A-{i:02d}", r.uniform(5e3, 4e5), 5000 * r.randint(1, 50),
                 r.choices(["clear", "check", "hold"], [8, 2, 1])[0], like=r.uniform(.01, .1)) for i in range(n)]


B = Brief(1_000_000, ("skincare",))


@pytest.mark.parametrize("seed", range(6))
@pytest.mark.parametrize("budget", [60_000, 600_000, 1_000_000, 10_000_000])
def test_limits_hold(seed, budget):
    p = solve(world(seed=seed), replace(B, budget=budget))
    assert p.spent == sum(x.cost for x in p.picks) <= budget
    assert len(p.picks) <= 6 and len(set(p.codes)) == len(p.codes)
    for x in p.picks:
        assert x.creator["trust"] != "hold"
        assert x.cost <= budget * 0.35 and 1 <= x.posts <= 3
        if x.creator["trust"] == "check":
            assert x.posts == 1 and x.cost <= budget * CHECK_CAP and x.basis == "low"


@pytest.mark.parametrize("seed", range(5))
def test_matches_brute_force(seed):
    cs, b = world(7, seed), replace(B, budget=300_000, max_creators=3)
    # The cost limit is a separate rule, so compare only when it removes nothing.
    ratios = sorted(o[0][1] / o[0][2] for c in cs if (o := options(c, b)))
    limit = 4 * ratios[len(ratios) // 4]
    groups = [[(0, 0, 0.0)] + [x for x in options(c, b) if x[1] <= limit * x[2]] for c in cs]
    best = max(sum(x[2] for x in combo) for combo in itertools.product(*groups)
               if sum(x[1] for x in combo) <= b.budget and sum(x[0] > 0 for x in combo) <= 3)
    assert solve(cs, b).value == pytest.approx(best)


def test_plan_changes_when_predictions_change():
    cs = world()
    p = solve(cs, B)
    top = p.codes[0]
    for c in cs:
        if c["code"] == top:
            for k in ("low", "mid", "high"):
                c["est"]["skincare"][k] /= 50
    assert top not in solve(cs, B).codes


def test_budget_cut_and_exclude():
    cs = world()
    p = solve(cs, B)
    cut = solve(cs, replace(B, budget=600_000))
    assert cut.spent <= 600_000 and cut.value <= p.value
    assert p.codes[0] not in solve(cs, replace(B, exclude=(p.codes[0],))).codes


def test_why_not_is_a_real_resolve():
    cs = world()
    p = solve(cs, B)
    out = next(c["code"] for c in cs if c["trust"] == "clear" and c["code"] not in p.codes and options(c, B))
    w = why_not(cs, p, out)
    assert w["result"] == "tested" and out in w["alt"].codes
    assert w["value_change"] <= 1e-9 and w["alt"].spent <= B.budget
    held = next(c["code"] for c in cs if c["trust"] == "hold")
    assert why_not(cs, p, held)["reason"] == "on hold"
    assert why_not(cs, p, "Z-99")["result"] == "unknown"


def test_forced_creators_that_cannot_fit_are_reported():
    cs = [make("A-01", 1e5, 300_000), make("A-02", 1e5, 300_000), make("A-03", 1e5, 300_000), make("A-04", 1e5, 300_000)]
    p = solve(cs, replace(B, include=("A-01", "A-02", "A-03", "A-04")))
    assert p.problems and p.spent <= B.budget


def test_check_uses_low_estimate_even_on_a_growing_topic():
    a, b = make("A-01", 1e5, 50_000), make("A-02", 1e5, 50_000, "check")
    assert options(b, B)[0][2] < options(a, B)[0][2] and len(options(b, B)) == 1


def test_range_is_ordered_and_tighter_than_adding_extremes():
    p = solve(world(), B)
    assert p.low < p.mid < p.high
    assert p.low > sum(x.est["low"] * x.posts for x in p.picks)
    assert p.high < sum(x.est["high"] * x.posts for x in p.picks)


def test_leaves_money_unspent_when_nothing_is_worth_it():
    cs = [make(f"A-{i:02d}", 1e5, 20_000) for i in range(3)] + [make("B-01", 100, 300_000)]
    p = solve(cs, B)
    assert "B-01" not in p.codes and p.spent == 180_000


def test_question_only_when_it_matters():
    same = [make(f"A-{i:02d}", 1e4 * (i + 1), 50_000) for i in range(20)]
    assert question(same, B, solve(same, B)) is None
    flip = [make(f"A-{i:02d}", 1e4 * (i + 1), 100_000, like=1 / (i + 1) ** 3) for i in range(20)]
    assert question(flip, B, solve(flip, B))["field"] == "goal"
    assert question(flip, replace(B, goal_stated=True), solve(flip, B)) is None


def test_empty_and_schedule():
    assert solve([], B).picks == []
    a, b = make("A-01", 1e5, 50_000), make("A-02", 1e5, 50_000, topic="makeup")
    p = solve([a, b], replace(B, topics=("skincare", "makeup")))
    s = schedule(p, {"skincare": {"growth": .2}, "makeup": {"growth": -.2}})
    assert s["A-02"][0] < s["A-01"][0]


def test_new_limits_hold():
    cs = world()
    p = solve(cs, replace(B, max_posts=1, creator_cap=0.2, max_creators=9))
    assert all(x.posts == 1 and x.cost <= 200_000 for x in p.picks)
    for i, c in enumerate(cs):
        c["subs"] = 10_000 * (i + 1)
    small = solve(cs, replace(B, max_subs=100_000))
    assert small.picks and all(x.creator["subs"] <= 100_000 for x in small.picks)
    # Asked for by name beats the size limit.
    big = next(c["code"] for c in cs if c["subs"] > 300_000 and c["trust"] == "clear" and options(c, B))
    assert big in solve(cs, replace(B, max_subs=100_000, include=(big,))).codes


def test_a_real_quote_replaces_the_simulated_price():
    cs = world()
    p = solve(cs, B)
    top = p.picks[0]
    dearer = solve(cs, replace(B, prices={top.creator["code"]: 340_000}))
    assert top.creator["code"] not in dearer.codes or next(x for x in dearer.picks if x.creator["code"] == top.creator["code"]).cost == 340_000


def test_alternatives_and_curve():
    cs = world()
    for i, c in enumerate(cs):
        c["subs"] = 20_000 * (i + 1)
    alt = alternatives(cs, B)
    assert set(alt) == {"current", "safest", "small", "big", "engagement"}
    assert all(p.spent <= B.budget for p in alt.values()) and len(alt["big"].picks) <= 3
    pts = curve(cs, B)
    assert [p.brief.budget for p in pts] == sorted(p.brief.budget for p in pts) and pts[-1].value >= pts[0].value
