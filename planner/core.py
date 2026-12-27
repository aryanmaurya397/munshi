"""The spending plan: who, how many posts, how much, and what to expect.

Pure Python with no third-party imports, so the live app and the backtest run
exactly the same code. All expected results come from the prediction files.
"""
import math
import random
from dataclasses import dataclass, field, replace

STEP = 5_000                      # rupees; the planner's smallest unit
CREATOR_CAP = 0.35                # most of the budget one creator can take
CHECK_CAP = 0.15                  # the same, for creators marked "Check"
MAX_POSTS = 3
REPEAT = (1.0, 0.85, 0.70)        # assumption: repeat posts reach some of the same people
WIDTH_PENALTY = 0.25              # how far a clear creator's estimate leans to its low end
MAX_COST_RATIO = 4.0              # leave money unspent rather than pay over 4x the typical cost
SHORTLIST = 90


@dataclass(frozen=True)
class Brief:
    budget: int
    topics: tuple                  # topic keys, most important first
    goal: str = "reach"            # "reach" (views) or "engagement" (likes)
    goal_stated: bool = False
    max_creators: int = 6
    include: tuple = ()
    exclude: tuple = ()
    cautious: bool = False         # plan everyone on the low estimate
    max_posts: int = MAX_POSTS      # per creator
    creator_cap: float = CREATOR_CAP
    min_subs: int = 0
    max_subs: int = 0              # 0 means no upper limit
    prices: dict = field(default_factory=dict)  # real quotes the manager typed in, by code
    product: str = ""
    audience: str = ""


@dataclass
class Pick:
    creator: dict
    topic: str
    posts: int
    cost: int
    value: float
    basis: str                     # "middle" or "low"
    est: dict = field(default_factory=dict)


@dataclass
class Plan:
    brief: Brief
    picks: list
    spent: int
    value: float
    low: int = 0
    mid: int = 0
    high: int = 0
    problems: list = field(default_factory=list)

    @property
    def codes(self):
        return [p.creator["code"] for p in self.picks]


def price_of(creator, brief):
    """A real quote from the manager always beats the simulated price."""
    return brief.prices.get(creator["code"], creator["price"])


def right_size(creator, brief):
    """Creators asked for by code are exempt from the size limits."""
    return creator["code"] in brief.include or (
        creator["subs"] >= brief.min_subs and (not brief.max_subs or creator["subs"] <= brief.max_subs))


def best_offer(creator, brief):
    """The creator's best requested topic, with planning value for one post."""
    best = None
    for rank, topic in enumerate(brief.topics):
        est = creator["est"].get(topic)
        if not est:
            continue
        low_basis = creator["trust"] == "check" or brief.cautious
        if low_basis:
            views = est["low"]
        else:
            views = math.exp((1 - WIDTH_PENALTY) * math.log(est["mid"]) + WIDTH_PENALTY * math.log(est["low"]))
        # Views from people who came for something else are worth less to the brand.
        value = views * (0.5 + 0.5 * min(1.0, est["fit"] / 0.5)) * (1.0 if rank == 0 else 0.85)
        if brief.goal == "engagement":
            value *= creator["like_rate"]
        if best is None or value > best[1]:
            best = (topic, value, est, "low" if low_basis else "middle")
    return best


def options(creator, brief):
    """Affordable post counts for one creator as (posts, cost, value)."""
    offer = best_offer(creator, brief)
    if not offer or creator["trust"] == "hold" or not right_size(creator, brief):
        return []
    check = creator["trust"] == "check"
    cap = brief.budget * (min(CHECK_CAP, brief.creator_cap) if check else brief.creator_cap)
    price = price_of(creator, brief)
    out, total = [], 0.0
    for n in range(1, (1 if check else min(MAX_POSTS, brief.max_posts)) + 1):
        total += offer[1] * REPEAT[n - 1]
        if n * price <= cap:
            out.append((n, n * price, total))
    return out


def solve(creators, brief):
    """Best mix within budget, creator limit and caps (multiple-choice knapsack)."""
    unit = max(STEP, math.ceil(brief.budget / 200 / 1000) * 1000)
    slots = int(brief.budget // unit)
    by_code = {c["code"]: c for c in creators}
    problems, forced = [], []
    for code in brief.include:
        c = by_code.get(code)
        if not c:
            problems.append((code, "unknown"))
        elif not options(c, brief):
            problems.append((code, blocker(c, brief)))
        else:
            forced.append(c)
    skip = set(brief.exclude) | {c["code"] for c in forced}
    pool = [(c, o) for c in creators if c["code"] not in skip and (o := options(c, brief))]

    # Typical cost of a unit of value among the better half; far dearer options are not worth it.
    ratios = sorted(o[0][1] / o[0][2] for _, o in pool if o[0][2] > 0)
    limit = ratios[len(ratios) // 4] * MAX_COST_RATIO if ratios else math.inf
    pool = [(c, [x for x in o if x[1] <= limit * x[2]]) for c, o in pool]
    pool = [(c, o) for c, o in pool if o]
    by_value = sorted(pool, key=lambda t: -t[1][-1][2])[:SHORTLIST]
    by_rate = sorted(pool, key=lambda t: -t[1][0][2] / t[1][0][1])[:SHORTLIST // 3]
    short = {c["code"]: (c, o) for c, o in by_value + by_rate}
    groups = [(c, options(c, brief), True) for c in forced] + [(c, o, False) for c, o in short.values()]

    # best[k][b] = (value, choices) using k creators and at most b budget units.
    K = max(brief.max_creators, len(forced))
    NO = -1.0
    best = [[NO] * (slots + 1) for _ in range(K + 1)]
    back = [[() for _ in range(slots + 1)] for _ in range(K + 1)]
    best[0] = [0.0] * (slots + 1)
    for gi, (_, opts, must) in enumerate(groups):
        steps = [(n, math.ceil(cost / unit), v) for n, cost, v in opts]
        for k in range(K, 0, -1):
            prev, prev_back, row, row_back = best[k - 1], back[k - 1], best[k], back[k]
            if must:
                row = best[k] = [NO] * (slots + 1)
                row_back = back[k] = [()] * (slots + 1)
            for n, w, v in steps:
                for b in range(w, slots + 1):
                    p = prev[b - w]
                    if p >= 0 and p + v > row[b]:
                        row[b] = p + v
                        row_back[b] = (gi, n, prev_back[b - w])
        if must:
            best[0] = [NO] * (slots + 1)
    k = max(range(K + 1), key=lambda i: best[i][slots])
    if best[k][slots] < 0:
        problems += [(c["code"], "does not fit the budget together") for c in forced]
        return solve(creators, replace(brief, include=()))._with(problems) if forced else Plan(brief, [], 0, 0.0)

    picks, node = [], back[k][slots]
    while node:
        gi, n, node = node
        c, opts, _ = groups[gi]
        topic, _, est, basis = best_offer(c, brief)
        cost, value = next((x[1], x[2]) for x in opts if x[0] == n)
        picks.append(Pick(c, topic, n, cost, value, basis, est))
    picks.sort(key=lambda p: -p.value)
    plan = Plan(brief, picks, sum(p.cost for p in picks), sum(p.value for p in picks), problems=problems)
    plan.low, plan.mid, plan.high = expected(plan)
    return plan


def _with(self, problems):
    self.problems = problems
    return self


Plan._with = _with


def blocker(creator, brief):
    """Why a creator cannot be used at all under this brief."""
    if creator["trust"] == "hold":
        return "on hold"
    if not best_offer(creator, brief):
        return "no posts on this topic"
    if not right_size(creator, brief):
        return "outside the size you asked for"
    return "one post costs more than the cap"


def expected(plan, draws=2000, seed=7):
    """80% range for total views, by simulating errors.

    Adding every creator's low (or high) would assume all go wrong together. We
    draw two-sided log errors whose 10/90 points match each creator's range; half
    of the variance is shared between posts of the same creator.
    """
    if not plan.picks:
        return 0, 0, 0
    rng, totals = random.Random(seed), []
    for _ in range(draws):
        t = 0.0
        for p in plan.picks:
            m = math.log(p.est["mid"])
            down, up = (m - math.log(p.est["low"])) / 1.2816, (math.log(p.est["high"]) - m) / 1.2816
            shared = rng.gauss(0, 1)
            for _ in range(p.posts):
                z = (shared + rng.gauss(0, 1)) / math.sqrt(2)
                t += math.exp(m + z * (up if z > 0 else down))
        totals.append(t)
    totals.sort()
    return tuple(int(totals[int(q * draws)]) for q in (0.1, 0.5, 0.9))


def why_not(creators, plan, code):
    """Actually try the creator: force them in, solve again, report the difference."""
    by_code = {c["code"]: c for c in creators}
    c = by_code.get(code)
    if not c:
        return {"code": code, "result": "unknown"}
    if code in plan.codes:
        return {"code": code, "result": "already in"}
    brief = plan.brief
    if not options(c, brief):
        return {"code": code, "result": "blocked", "reason": blocker(c, brief), "creator": c}
    alt = solve(creators, replace(brief, include=tuple(set(brief.include) | {code}),
                                  exclude=tuple(x for x in brief.exclude if x != code)))
    return {"code": code, "result": "tested", "creator": c, "alt": alt,
            "dropped": [x for x in plan.codes if x not in alt.codes],
            "added": [x for x in alt.codes if x not in plan.codes],
            "value_change": alt.value / plan.value - 1 if plan.value else 0.0,
            "mid_change": alt.mid - plan.mid}


def question(creators, brief, plan):
    """One clarifying question, only if the answer would really change the plan."""
    if brief.goal_stated:
        return None
    other = solve(creators, replace(brief, goal="engagement" if brief.goal == "reach" else "reach"))
    a, b = set(plan.codes), set(other.codes)
    changed = len(b - a)
    if not b or changed < max(2, len(b) / 3):
        return None
    return {"field": "goal", "options": ["reach", "engagement"], "changed": changed, "of": len(b)}


STYLES = {
    "safest": dict(cautious=True),
    "small": dict(min_subs=0, max_subs=100_000, max_creators=10, creator_cap=0.25),
    "big": dict(min_subs=500_000, max_subs=0, max_creators=3, creator_cap=0.6),
}


def alternatives(creators, brief):
    """The same brief solved in different styles, so the manager can compare real plans."""
    other = "engagement" if brief.goal == "reach" else "reach"
    out = {"current": solve(creators, brief)}
    for name, change in (STYLES | {other: dict(goal=other, goal_stated=True)}).items():
        out[name] = solve(creators, replace(brief, include=(), **change))
    return out


def curve(creators, brief, steps=(0.25, 0.5, 0.75, 1, 1.5, 2, 3)):
    """What more or less money would buy, each point a full solve."""
    out = []
    for s in steps:
        budget = max(25_000, int(round(brief.budget * s / 5000) * 5000))
        out.append(solve(creators, replace(brief, budget=budget)))
    return out


def schedule(plan, trends):
    """Posts in fading topics go first; growing topics can wait for more demand."""
    order = sorted(plan.picks, key=lambda p: trends.get(p.topic, {}).get("growth", 0.0))
    out, week = {}, 1
    for p in order:
        out[p.creator["code"]] = [week + 2 * i for i in range(p.posts)]
        week = min(4, week + 1)
    return out
