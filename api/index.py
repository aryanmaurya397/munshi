"""Munshi's live API. Stateless: the page sends the current brief back with each pushback."""
import json, math
from dataclasses import replace
from pathlib import Path

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field, ValidationError

from planner.core import Brief, alternatives, best_offer, curve, price_of, solve, why_not

from . import memo
from .brief import HIGH, LOW, edit, parse

DATA = Path(__file__).resolve().parent.parent / "data"
load = lambda n: json.loads((DATA / n).read_text())
CREATORS, TREND, NAMES = load("creators.json"), load("trends.json"), load("topics.json")
KNOWN = {c["code"]: c for c in CREATORS}
app = FastAPI(title="Munshi", docs_url=None, redoc_url=None, openapi_url=None)


class BriefIn(BaseModel):
    budget: int = Field(ge=LOW, le=HIGH)
    topics: list[str] = Field(min_length=1, max_length=3)
    goal: str = Field("reach", pattern="^(reach|engagement)$")
    goal_stated: bool = False
    max_creators: int = Field(6, ge=1, le=10)
    include: list[str] = Field([], max_length=10)
    exclude: list[str] = Field([], max_length=200)
    cautious: bool = False
    max_posts: int = Field(3, ge=1, le=3)
    creator_cap: float = Field(0.35, ge=0.1, le=1)
    min_subs: int = Field(0, ge=0, le=200_000_000)
    max_subs: int = Field(0, ge=0, le=200_000_000)
    prices: dict[str, int] = Field({}, max_length=50)
    product: str = Field("", max_length=60)
    audience: str = Field("", max_length=60)

    def real(self):
        if any(t not in NAMES for t in self.topics):
            raise HTTPException(422, "unknown topic")
        if any(k not in KNOWN or not 1000 <= v <= HIGH for k, v in self.prices.items()):
            raise HTTPException(422, "bad quote")
        d = self.model_dump()
        return Brief(**{k: tuple(v) if isinstance(v, list) else v for k, v in d.items()})


class Goal(BaseModel):
    """`set` holds choices made on the home page; `quick` asks for a preview without the language model."""
    text: str = Field(min_length=1, max_length=600)
    quick: bool = False
    set: dict[str, int | bool | str] = Field({}, max_length=8)

    def changes(self):
        ok = {"budget", "goal", "goal_stated", "min_subs", "max_subs", "cautious", "product", "audience"}
        return {k: v for k, v in self.set.items() if k in ok}


class Push(BaseModel):
    text: str = Field(min_length=1, max_length=400)
    brief: BriefIn


class Approved(BaseModel):
    brief: BriefIn


@app.post("/api/plan")
def plan(g: Goal):
    s = g.changes()
    if s.get("product") and s.get("budget"):
        # Home page: topics come from the product alone, the same way for the preview and the written plan.
        b, missing = parse(f"{s['product']}, ₹{s['budget']}", NAMES, model="if needed")
    else:
        b, missing = parse(g.text, NAMES, model=not g.quick)
    if missing:
        return {"ask": missing}
    if g.set:
        try:
            b = BriefIn(**(vars(b) | {"topics": list(b.topics), "include": [], "exclude": []} | g.changes())).real()
        except ValidationError:
            raise HTTPException(422, "bad choice")
    return {"memo": memo.write(CREATORS, solve(CREATORS, b), TREND, NAMES, wording=not g.quick)}


@app.post("/api/revise")
def revise(p: Push):
    b = p.brief.real()
    old = solve(CREATORS, b)
    action, v = edit(p.text, b, KNOWN, NAMES)
    say = lambda text, **k: {"answer": text, **k}
    if action == "unknown_code":
        return say(f"I have no creator called {v}. Codes look like {old.codes[0] if old.codes else 'A-17'}.")
    if action == "unclear":
        return say("I did not follow that. You can change the budget, ask about a creator by code, remove or add one, ask for fewer creators, or ask me to play it safer.")
    if action == "why":
        row = next((x for x in memo.write(CREATORS, old, TREND, NAMES, wording=False)["picks"] if x["code"] == v), None)
        if row:
            return say(f"{v}: {row['reason']} Expect about {row['mid_text']} views a post.")
        action = "why_not"
    if action == "why_not":
        w = why_not(CREATORS, old, v)
        return say(f"{v}: {memo.why_not_text(w, old, NAMES)}", swap=v if w["result"] == "tested" else None)
    if action == "exclude":
        n = replace(b, exclude=tuple(dict.fromkeys(b.exclude + v)), include=tuple(x for x in b.include if x not in v))
    elif action == "include":
        n = replace(b, include=tuple(dict.fromkeys(b.include + v)), exclude=tuple(x for x in b.exclude if x not in v))
    elif action == "quote":
        n = replace(b, prices=b.prices | {v[0]: v[1]})
    elif action == "size":
        n = replace(b, min_subs=v[0], max_subs=v[1])
    elif action == "goal":
        n = replace(b, goal=v, goal_stated=True)
    else:
        n = replace(b, **{action: v})
    return changed(old, n)


def changed(old, brief, wording=True):
    new = solve(CREATORS, brief)
    diff = memo.compare(old, new)
    return {"memo": memo.write(CREATORS, new, TREND, NAMES, wording), "diff": diff, "answer": diff["cost"]}


class Adjust(BaseModel):
    brief: BriefIn
    to: BriefIn


@app.post("/api/adjust")
def adjust(a: Adjust):
    """The same as a pushback, but from the controls. Template wording keeps sliders quick and free."""
    return changed(solve(CREATORS, a.brief.real()), a.to.real(), wording=False)


@app.post("/api/options")
def styles(a: Approved):
    return {"options": [memo.style(k, p) for k, p in alternatives(CREATORS, a.brief.real()).items()]}


@app.post("/api/curve")
def money_curve(a: Approved):
    return {"points": [{"budget": p.brief.budget, "budget_text": memo.rupees(p.brief.budget), "spent": p.spent, "low": p.low, "mid": p.mid, "high": p.high,
                        "mid_text": memo.views(p.mid), "low_text": memo.views(p.low), "high_text": memo.views(p.high), "creators": len(p.picks)}
                       for p in curve(CREATORS, a.brief.real())]}


class Search(BaseModel):
    brief: BriefIn
    topic: str = Field("", max_length=40)
    trust: str = Field("", pattern="^(clear|check|hold|)$")
    size: str = Field("", pattern="^(small|mid|big|)$")
    code: str = Field("", max_length=8)
    sort: str = Field("value", pattern="^(value|views|subscribers|price|likes)$")
    page: int = Field(0, ge=0, le=500)


@app.post("/api/creators")
def creators(s: Search):
    b = s.brief.real()
    b = replace(b, topics=(s.topic,)) if s.topic in NAMES else b
    lo, hi = {"small": (0, 1e5), "mid": (1e5, 5e5), "big": (5e5, 1e12), "": (0, 1e12)}[s.size]
    rows = []
    for c in CREATORS:
        if (s.trust and c["trust"] != s.trust) or not lo <= c["subs"] < hi or s.code.upper() not in c["code"]:
            continue
        if o := best_offer(c, b):
            price = price_of(c, b)
            rows.append({"code": c["code"], "topic": NAMES[o[0]], "subs": c["subs"], "subs_text": memo.views(c["subs"]), "trust": c["trust"], "low": o[2]["low"], "mid": o[2]["mid"],
                         "high": o[2]["high"], "mid_text": memo.views(o[2]["mid"]), "low_text": memo.views(o[2]["low"]), "high_text": memo.views(o[2]["high"]), "price": price, "price_text": memo.rupees(price),
                         "per_1000": round(1000 * price / o[2]["mid"]), "per_1000_text": memo.rupees(round(1000 * price / o[2]["mid"])), "likes": round(100 * c["like_rate"], 1)})
    key = {"value": lambda r: r["per_1000"], "views": lambda r: -r["mid"], "subscribers": lambda r: -r["subs"], "price": lambda r: r["price"], "likes": lambda r: -r["likes"]}[s.sort]
    rows.sort(key=lambda r: (key(r), r["code"]))
    return {"total": len(rows), "rows": rows[s.page * 30:(s.page + 1) * 30]}


class One(BaseModel):
    brief: BriefIn
    code: str = Field(max_length=8)


@app.post("/api/creator")
def creator(o: One):
    """Everything known about one creator, and what including them would do."""
    c, b = KNOWN.get(o.code.upper()), o.brief.real()
    if not c:
        raise HTTPException(404, "unknown creator")
    plan = solve(CREATORS, b)
    asks = ["Views, reach and audience age and country for the last 90 days", f"Results of their last paid post on {NAMES[max(c['est'], key=lambda t: c['est'][t]['n'])]}",
            "The final price, and what happens if the post underperforms"]
    if c["trust"] != "clear":
        asks.insert(0, f"An explanation for this: {memo.flags(c)}")
    price = price_of(c, b)
    return {"code": c["code"], "subs_text": memo.views(c["subs"]), "recent_text": memo.views(c["recent"]), "likes": round(100 * c["like_rate"], 1), "trust": c["trust"], "flags": memo.flags(c),
            "price": price, "price_text": memo.rupees(price), "quoted": c["code"] in b.prices, "in_plan": c["code"] in plan.codes, "ask": asks,
            "topics": [{"topic": NAMES[t], "asked": t in b.topics, "n": e["n"], "low": e["low"], "mid": e["mid"], "high": e["high"], "low_text": memo.views(e["low"]), "mid_text": memo.views(e["mid"]),
                        "high_text": memo.views(e["high"]), "share": round(100 * e["fit"])} for t, e in sorted(c["est"].items(), key=lambda x: -x[1]["n"])],
            "verdict": memo.why_not_text(why_not(CREATORS, plan, c["code"]), plan, NAMES)}


@app.get("/api/home")
def home():
    r = load("results.json")
    m = r["later_posts"]
    return {"creators": len(CREATORS), "coverage": round(100 * m["models"]["full"]["coverage"]), "tested": m["posts"], "provisional": r.get("provisional", False)}


@app.get("/api/topics")
def topics():
    count = {}
    for c in CREATORS:
        for t in c["est"]:
            count[t] = count.get(t, 0) + 1
    return [{"key": k, "name": v, "creators": count.get(k, 0)} for k, v in NAMES.items()]


@app.post("/api/reveal")
def reveal(a: Approved):
    """What the chosen creators' next posts on the topic really got, July to September 2019."""
    real, p = load("reveal.json"), solve(CREATORS, a.brief.real())
    rows, total, seen_mid = [], 0, 0
    for x in p.picks:
        got = real.get(x.creator["code"], {}).get(x.topic, [])[:x.posts]
        other = "" if got else ", ".join(memo.views(v) for v in real.get(x.creator["code"], {}).get("any", []))
        rows.append({"code": x.creator["code"], "other": other, "posts": [{"views": v, "text": memo.views(v), "inside": x.est["low"] <= v <= x.est["high"],
                                                            "side": "below" if v < x.est["low"] else "above" if v > x.est["high"] else "inside"} for v in got],
                     "missing": x.posts - len(got)})
        total += sum(got)
        seen_mid += x.est["mid"] * len(got)
    flat = [q for r in rows for q in r["posts"]]
    inside = sum(q["inside"] for q in flat)
    missing = sum(r["missing"] for r in rows)
    text = f"{inside} of {len(flat)} posts landed inside my range." if flat else "None of these creators posted on the topic again in this period."
    if flat:
        text += f" Together they got {memo.views(total)} views; my middle estimates for those same posts add up to {memo.views(seen_mid)}."
    if missing:
        text += f" {memo.posts(missing)} I planned {'has' if missing == 1 else 'have'} no matching real post, so {'it is' if missing == 1 else 'they are'} not counted."
    return {"rows": rows, "text": text}


@app.get("/api/results")
def results():
    return load("results.json")
