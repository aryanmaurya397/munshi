"""From a solved plan to the one-page memo. Every number here is computed, never written by a model."""
import json
import re

from planner.core import best_offer, options, price_of, question, schedule, why_not

from .llm import ask, fill

WHY = {"jump": "subscribers jumped in a single week with no matching rise in views", "drop": "a sudden loss of subscribers in a single week",
       "quiet": "very few views for this many subscribers", "likes": "unusually few likes for the views", "odd": "an unusual mix of numbers compared with similar creators"}
CLEAR_BY = "Ask the creator for their own audience statistics for the last 90 days before paying."
BLOCK = {"on hold": "their numbers need checking first", "no posts on this topic": "they have hardly posted about this topic",
         "outside the size you asked for": "they are outside the creator size you asked for",
         "one post costs more than the cap": "one post would take more of the budget than I allow for a single creator",
         "does not fit the budget together": "the creators you asked for do not fit the budget together", "unknown": "I have no creator with that code"}


def rupees(n):
    if n >= 1e7:
        return f"₹{n / 1e7:.2f}".rstrip("0").rstrip(".") + " crore"
    if n >= 1e5:
        return f"₹{n / 1e5:.2f}".rstrip("0").rstrip(".") + " lakh"
    return f"₹{n:,.0f}"


def views(n):
    n = float(f"{max(n, 0):.2g}")
    if n >= 1e7:
        return f"{n / 1e7:.2g} crore"
    if n >= 1e5:
        return f"{n / 1e5:.2g} lakh" if n < 1e6 else f"{n / 1e5:.0f} lakh"
    return f"{n:,.0f}"


def pct(x):
    return f"{abs(x) * 100:.0f}%"


def posts(n):
    return f"{n} post" + ("s" if n != 1 else "")


def flags(c):
    return " and ".join(WHY[w] for w in c["why"])


def reason(p, trend, names):
    """Template wording for one creator. True on its own, so it needs no language model."""
    e, c, t = p.est, p.creator, names[p.topic]
    out = []
    if e["lift"] >= 0.1:
        out.append(f"Their {t} posts get about {pct(e['lift'])} more views than their usual posts.")
    elif e["lift"] <= -0.1:
        out.append(f"Their {t} posts get about {pct(e['lift'])} fewer views than their usual posts, but they are still good value at this price.")
    else:
        out.append(f"Their {t} posts do about as well as their usual posts.")
    if trend.get("used") and abs(g := trend["topics"].get(p.topic, {}).get("growth", 0)) >= 0.03:
        out.append(f"Interest in {t} may {'grow a little faster' if g > 0 else 'grow a little slower'} than in other topics, so " + ("there is no rush to post." if g > 0 else "these posts go first."))
    if c["trust"] == "check":
        out.append(f"Worth checking: {flags(c)}. So I planned one post only, on the low estimate.")
    elif e["n"] < 8:
        out.append(f"I am less sure here: I have only seen {e['n']} of their posts on this.")
    elif e["high"] / e["low"] > 12:
        out.append("Their results swing a lot from post to post.")
    return " ".join(out)


# A number is locked together with the words that give it meaning, so a model cannot swap two of them.
LOCKED = re.compile(r"\d[\d,.]*%? (?:more|fewer) views|\d+ of their posts|\d[\d,.]*\d%?|\d%?")


def reworded(rows, brief):
    """Ask the model to smooth the wording. Any line that fails the number guard keeps its template."""
    if not rows:
        return False
    facts, given = {}, []
    for i, r in enumerate(rows):
        key, n = f"p{i}", 0
        def slot(m):
            nonlocal n
            n += 1
            facts[f"{key}.v{n}"] = m.group(0)
            return "{" + f"{key}.v{n}" + "}"
        given.append({"id": key, "means": {}, "text": LOCKED.sub(slot, r["reason"])})
    for g in given:
        g["means"] = {k: v for k, v in facts.items() if k.startswith(g["id"] + ".")}
    got = ask("Rewrite each reason so it reads like a calm, plain-spoken colleague advising a marketing manager. At most two short sentences each. "
              "Keep every {slot} exactly as written; \"means\" shows the words that will replace it, so do not repeat them. Use no other numbers or number words, add no new facts, never call a creator fake or dishonest. "
              'Reply with JSON only: {"p0": "text", ...}\n' + json.dumps(given))
    if not got:
        return False
    done = 0
    for i, r in enumerate(rows):
        text = got.get(f"p{i}")
        need = [k for k in facts if k.startswith(f"p{i}.")]
        new = fill(text, facts)
        # Dropping a warning or a figure would change the meaning.
        if new and all("{" + k + "}" in text for k in need) and ("low estimate" in new or "low estimate" not in r["reason"]) \
                and not any(w in new.lower() for w in ("fake", "fraud", "bought", "dishonest", "guarantee")):
            r["reason"] = new
            done += 1
    return done > 0


def given_up(creators, plan, names):
    """The biggest on-topic accounts left out, each really tested, plus one on hold."""
    b, rows = plan.brief, []
    rest = sorted((c for c in creators if c["code"] not in plan.codes and best_offer(c, b)), key=lambda c: -c["subs"])
    fine = [c for c in rest if c["trust"] != "hold"]
    # At most one that is simply too dear; the others get a real comparison.
    dear, fits = [c for c in fine if not options(c, b)][:1], [c for c in fine if options(c, b)][:2]
    for c in dear + fits:
        w = why_not(creators, plan, c["code"])
        rows.append({"code": c["code"], "text": f"{views(c['subs'])} subscribers. " + why_not_text(w, plan, names)})
    for c in [c for c in rest if c["trust"] == "hold"][:1]:
        rows.append({"code": c["code"], "text": f"On hold, not rejected: {flags(c)}. {CLEAR_BY}"})
    return rows


def why_not_text(w, plan, names):
    code = w["code"]
    if w["result"] == "already in":
        return f"{code} is already in the plan."
    if w["result"] == "unknown":
        return f"I have no creator called {code}."
    if w["result"] == "blocked":
        extra = f" ({flags(w['creator'])}) {CLEAR_BY}" if w["reason"] == "on hold" else ""
        return f"I left them out because {BLOCK[w['reason']]}.{extra}"
    d = w["alt"].mid - plan.mid
    swap = f"{' and '.join(w['dropped'])} would have to go" if w["dropped"] else "nobody would have to go"
    if w["dropped"] and w["added"][1:]:
        swap += f" and {' and '.join(x for x in w['added'] if x != code)} would come in"
    size = abs(d) / plan.mid if plan.mid else 0
    if size < 0.02:
        end = "expected views stay about the same, but the plan fits your goal slightly less well"
    elif d < 0:
        end = f"you would expect about {views(-d)} fewer views ({pct(size)} less)"
    else:
        end = f"you would expect about {views(d)} more views, but from a less suitable or less certain mix"
    return f"I tried them. {swap[0].upper() + swap[1:]}, and {end}."


def doubts(plan, trend, names):
    out = []
    if plan.picks:
        wide = max(plan.picks, key=lambda p: p.est["high"] / p.est["low"])
        out.append(f"{wide.creator['code']} is the least certain: a single post could land anywhere from {views(wide.est['low'])} to {views(wide.est['high'])} views.")
        big = max(plan.picks, key=lambda p: p.est["mid"] * p.posts)
        share = big.est["mid"] * big.posts / sum(p.est["mid"] * p.posts for p in plan.picks)
        if share > 0.4:
            out.append(f"About {pct(share)} of the expected views rest on {big.creator['code']} alone.")
    out.append("I learned from ordinary posts. A paid post for your brand may do worse.")
    if plan.brief.audience:
        out.append(f"I cannot see who watches, so I cannot confirm these viewers are {plan.brief.audience}. Ask each creator for audience figures.")
    if not trend.get("used"):
        out.append("My trend forecasts did no better than assuming no change, so I did not use them.")
    return out


def write(creators, plan, trend, names, wording=True):
    b = plan.brief
    when = schedule(plan, trend["topics"] if trend.get("used") else {})
    rows = [{"code": p.creator["code"], "topic": names[p.topic], "posts": p.posts, "cost": p.cost, "cost_text": rupees(p.cost), "price": price_of(p.creator, b), "quoted": p.creator["code"] in b.prices,
             "like_rate": p.creator["like_rate"], "subs": p.creator["subs"], "trust": p.creator["trust"],
             "low": p.est["low"], "mid": p.est["mid"], "high": p.est["high"], "low_text": views(p.est["low"]), "mid_text": views(p.est["mid"]), "high_text": views(p.est["high"]),
             "subs_text": views(p.creator["subs"]), "weeks": when[p.creator["code"]], "reason": reason(p, trend, names)} for p in plan.picks]
    used = reworded(rows, b) if wording else False
    left = b.budget - plan.spent
    if rows:
        head = f"I'd back {len(rows)} creator{'s' if len(rows) != 1 else ''} and spend {rupees(plan.spent)} of your {rupees(b.budget)}."
        sub = f"Expect about {views(plan.mid)} views in total, likely between {views(plan.low)} and {views(plan.high)}."
    else:
        head, sub = "I would not spend this budget yet.", "No creator I can stand behind fits this topic and budget."
    note = f"I left {rupees(left)} unspent. Nothing else was worth its price within the limits I keep." if rows and left >= max(25_000, 0.08 * b.budget) else ""
    q = question(creators, b, plan)
    likes = sum(p.est["mid"] * p.posts * p.creator["like_rate"] for p in plan.picks)
    return {"likes_text": views(likes), "per_1000_text": rupees(round(1000 * plan.spent / plan.mid)) if plan.mid else "",
            "low_text": views(plan.low), "mid_text": views(plan.mid), "high_text": views(plan.high), "spent_text": rupees(plan.spent),
            "brief": {"max_posts": b.max_posts, "creator_cap": b.creator_cap, "min_subs": b.min_subs, "max_subs": b.max_subs, "prices": b.prices, "budget": b.budget, "budget_text": rupees(b.budget), "topics": list(b.topics), "topic_names": [names[t] for t in b.topics], "goal": b.goal, "goal_stated": b.goal_stated,
                      "max_creators": b.max_creators, "include": list(b.include), "exclude": list(b.exclude), "cautious": b.cautious, "product": b.product, "audience": b.audience},
            "headline": head, "summary": sub, "note": note, "spent": plan.spent, "low": plan.low, "mid": plan.mid, "high": plan.high, "value": plan.value, "picks": rows,
            "problems": [f"{c}: {BLOCK.get(r, r)}." for c, r in plan.problems], "gave_up": given_up(creators, plan, names), "doubts": doubts(plan, trend, names),
            "question": {"text": f"Do you want as many people as possible to see this, or people who react? {q['changed']} of the {q['of']} creators would change.",
                         "options": [{"label": "Most views", "text": "Go for reach"}, {"label": "Most likes per view", "text": "Go for engagement"}]} if q else None,
            "worded_by_model": used}


TITLES = {"current": ("Your plan", "As it stands now."), "safest": ("Play it safe", "Every creator judged on their low estimate."),
          "small": ("Many small voices", "Up to ten creators under 1 lakh subscribers."), "big": ("A few big names", "Up to three creators above 5 lakh subscribers."),
          "engagement": ("Most reactions", "Chosen for likes, not views."), "reach": ("Most views", "Chosen for views, not likes.")}


def style(name, plan):
    title, text = TITLES[name]
    likes = sum(p.est["mid"] * p.posts * p.creator["like_rate"] for p in plan.picks)
    b = plan.brief
    return {"name": name, "title": title, "text": text, "creators": plan.codes, "posts": sum(p.posts for p in plan.picks), "spent": plan.spent, "spent_text": rupees(plan.spent),
            "low": plan.low, "mid": plan.mid, "high": plan.high, "low_text": views(plan.low), "mid_text": views(plan.mid), "high_text": views(plan.high),
            "likes_text": views(likes), "per_1000_text": rupees(round(1000 * plan.spent / plan.mid)) if plan.mid else "",
            "checks": sum(p.creator["trust"] == "check" for p in plan.picks),
            "change": {k: getattr(b, k) for k in ("goal", "goal_stated", "cautious", "min_subs", "max_subs", "max_creators", "creator_cap")} | {"include": list(b.include)}}


def compare(old, new):
    """What a pushback changed, line by line, and what it costs."""
    a, b = {p.creator["code"]: p for p in old.picks}, {p.creator["code"]: p for p in new.picks}
    lines = {c: "new" for c in b if c not in a} | {c: f"was {posts(a[c].posts)}" for c in b if c in a and (a[c].posts != b[c].posts)}
    gone = [c for c in a if c not in b]
    if not lines and not gone:
        return {"lines": {}, "gone": [], "cost": "This does not change who I would back."}
    d, s = new.mid - old.mid, new.spent - old.spent
    cost = f"Expected views {'rise' if d > 0 else 'fall'} by about {views(abs(d))} ({pct(d / old.mid)})" if old.mid and abs(d) / old.mid >= 0.02 else "Expected views stay about the same"
    cost += f", and you spend {rupees(abs(s))} {'more' if s > 0 else 'less'}." if abs(s) >= 5000 else ", for the same money."
    return {"lines": lines, "gone": gone, "cost": cost}
