import json, os, re

import pytest
from fastapi.testclient import TestClient

for k in ("GEMINI_API_KEY", "GROQ_API_KEY"):
    os.environ.pop(k, None)
from api import brief as B, index, llm, memo

C = TestClient(index.app)
GOAL = "Launching a sunscreen for college students, ₹10 lakh"


@pytest.mark.parametrize("text,want", [("₹10 lakh", 1_000_000), ("10L", 1_000_000), ("1.5 crore", 15_000_000), ("Rs. 6,00,000", 600_000),
                                       ("500k", 500_000), ("around ten lakhs to play with", 1_000_000), ("twenty five lakh", 2_500_000), ("one crore", 10_000_000), ("budget 750000", 750_000), ("5 creators", None), ("why not B-600?", None), ("₹50", None)])
def test_money(text, want):
    assert (B.money(text) or [None])[0] == want


def test_brief_needs_budget_and_topic():
    assert "budget" in C.post("/api/plan", json={"text": "launching a sunscreen"}).json()["ask"]
    assert "selling" in C.post("/api/plan", json={"text": "zzz ₹10 lakh"}).json()["ask"]


def test_memo_and_pushback():
    m = C.post("/api/plan", json={"text": GOAL}).json()["memo"]
    assert m["brief"]["budget"] == 1_000_000 and m["brief"]["topics"][0] == "skincare" and m["brief"]["audience"] == "college students"
    assert m["picks"] and m["spent"] <= 1_000_000 and m["low"] < m["mid"] < m["high"]
    cut = C.post("/api/revise", json={"text": "cut to ₹3 lakh", "brief": m["brief"]}).json()
    assert cut["memo"]["spent"] <= 300_000 and cut["answer"]
    top = m["picks"][0]["code"]
    out = C.post("/api/revise", json={"text": f"remove {top}", "brief": m["brief"]}).json()
    assert top not in [p["code"] for p in out["memo"]["picks"]] and top in out["diff"]["gone"]
    other = next(c["code"] for c in index.CREATORS if c["code"] not in [p["code"] for p in m["picks"]] and "skincare" in c["est"] and c["trust"] == "clear")
    ans = C.post("/api/revise", json={"text": f"why not {other}?", "brief": m["brief"]}).json()
    assert "tried" in ans["answer"] or "left them out" in ans["answer"]
    assert "no creator" in C.post("/api/revise", json={"text": "why not Z-999?", "brief": m["brief"]}).json()["answer"]
    r = C.post("/api/reveal", json={"brief": m["brief"]}).json()
    assert len(r["rows"]) == len(m["picks"]) and r["text"]


def test_bad_input_is_refused():
    assert C.post("/api/revise", json={"text": "x", "brief": {"budget": 5, "topics": ["skincare"]}}).status_code == 422
    assert C.post("/api/revise", json={"text": "x", "brief": {"budget": 500000, "topics": ["nope"]}}).status_code == 422


def test_number_guard():
    f = {"p0.v1": "40%"}
    assert llm.fill("Up {p0.v1} on usual.", f) == "Up 40% on usual."
    for bad in ("Up 40% on usual.", "Twice the views, {p0.v1}.", "Up {p9.v1}.", "Reaches millions.", "Up {p0.v1", "", None, "₹ value"):
        assert llm.fill(bad, f) is None


def test_model_cannot_slip_numbers_or_accusations_into_the_memo(monkeypatch):
    base = C.post("/api/plan", json={"text": GOAL}).json()["memo"]
    for line in ("They get 9,999,999 views.", "Their audience is fake.", "A great pick."):
        monkeypatch.setattr(memo, "ask", lambda _: {f"p{i}": line for i in range(10)})
        m = C.post("/api/plan", json={"text": GOAL}).json()["memo"]
        for a, b in zip(base["picks"], m["picks"]):
            assert b["reason"] == a["reason"] or (not re.search(r"\d", a["reason"]) and line == "A great pick." and "low estimate" not in a["reason"])


def test_model_brief_is_checked(monkeypatch):
    monkeypatch.setattr(B, "ask", lambda _: {"topics": ["hacking", "makeup"], "product": "miracle cure", "audience": "college students"})
    b, _ = B.parse(GOAL, index.NAMES)
    assert b.topics[0] == "makeup" and b.product == "" and b.audience == "college students" and b.budget == 1_000_000


def test_exports_hold_no_channel_ids():
    text = "".join(p.read_text() for p in index.DATA.glob("*.json"))
    assert not re.search(r"UC[\w-]{22}", text) and "youtube.com" not in text


def test_given_up_includes_a_real_comparison():
    m = C.post("/api/plan", json={"text": GOAL}).json()["memo"]
    assert any("I tried them" in g["text"] for g in m["gave_up"])


@pytest.mark.parametrize("text,want", [("A-10 quoted ₹40,000", ("quote", ("A-10", 40_000))), ("only small creators", ("size", (0, 100_000))), ("get me famous people", ("size", (500_000, 0))),
                                       ("at most 2 posts each", ("max_posts", 2)), ("cut to 6 lakh", ("budget", 600_000)), ("play it safer", ("cautious", True)), ("fewer creators", ("max_creators", 4)),
                                       ("what about A-10?", ("why_not", "A-10")), ("remove A-10", ("exclude", ("A-10",))), ("asdf", ("unclear", None))])
def test_pushback_words(text, want):
    assert B.edit(text, B.Brief(1_000_000, ("makeup",)), {"A-10"}, index.NAMES) == want


def test_every_option_endpoint():
    b = C.post("/api/plan", json={"text": GOAL}).json()["memo"]["brief"]
    opts = C.post("/api/options", json={"brief": b}).json()["options"]
    assert len(opts) == 5 and all(o["spent"] <= b["budget"] for o in opts)
    pts = C.post("/api/curve", json={"brief": b}).json()["points"]
    assert len(pts) == 7 and pts[3]["budget"] == b["budget"]
    r = C.post("/api/creators", json={"brief": b, "sort": "views"}).json()
    mids = [x["mid"] for x in r["rows"]]
    assert r["total"] and mids == sorted(mids, reverse=True)
    one = C.post("/api/creator", json={"brief": b, "code": r["rows"][0]["code"]}).json()
    assert one["topics"] and one["verdict"] and one["ask"]
    assert C.post("/api/creator", json={"brief": b, "code": "Z-999"}).status_code == 404
    a = C.post("/api/adjust", json={"brief": b, "to": b | {"budget": 400_000, "max_posts": 1}}).json()
    assert a["memo"]["spent"] <= 400_000 and all(p["posts"] == 1 for p in a["memo"]["picks"])
    assert C.post("/api/adjust", json={"brief": b, "to": b | {"prices": {"Z-999": 5000}}}).status_code == 422
    assert C.get("/api/topics").json()


@pytest.mark.parametrize("product", ["sunscreen", "wireless earbuds", "protein bars", "a budgeting app", "sneakers", "coffee", "a phone", "an exam course", "a travel bag", "toys"])
def test_every_home_suggestion_is_understood(product):
    r = C.post("/api/plan", json={"text": f"Launching {product} for everyone, ₹1000000", "quick": True, "set": {"budget": 800_000, "max_subs": 500_000, "cautious": True, "product": product}}).json()
    b = r["memo"]["brief"]
    assert b["budget"] == 800_000 and b["max_subs"] == 500_000 and b["cautious"] and b["product"] == product


def test_home_choices_are_checked():
    ask = lambda s: C.post("/api/plan", json={"text": "sunscreen ₹10 lakh", "quick": True, "set": s}).status_code
    assert ask({"budget": 5}) == 422 and ask({"goal": "fame"}) == 422 and ask({"max_creators": 9}) == 200
    assert C.get("/api/home").json()["creators"] == len(index.CREATORS)


def test_a_busy_model_hands_over_to_the_next(monkeypatch):
    tried = []
    def fake(prompt, key, model="", wait=0):
        tried.append(model)
        if len(tried) == 1:
            raise TimeoutError
        return '{"ok": true}'
    monkeypatch.setenv("GEMINI_API_KEY", "x")
    monkeypatch.setattr(llm, "_gemini", fake)
    assert llm.ask("a prompt nobody else uses") == {"ok": True} and tried == llm.GEMINI[:2]


def test_numbers_stay_with_their_meaning(monkeypatch):
    before = "Their pets posts get about 30% fewer views than their usual posts. I am less sure here: I have only seen 4 of their posts on this."
    rows = [{"reason": before}]
    monkeypatch.setattr(memo, "ask", lambda p: {"p0": "I have seen {p0.v2} on this. Expect about {p0.v1} than usual."})
    assert memo.reworded(rows, None) and rows[0]["reason"] == "I have seen 4 of their posts on this. Expect about 30% fewer views than usual."
    # Every number the templates can produce beside views or posts is locked with its words.
    assert memo.LOCKED.findall(before) == ["30% fewer views", "4 of their posts"]


def test_every_topic_chip_works_without_a_model():
    for key, name in index.NAMES.items():
        r = C.post("/api/plan", json={"text": name, "quick": True, "set": {"budget": 1_000_000, "product": name}}).json()
        assert key in r["memo"]["brief"]["topics"], name


def test_preview_and_plan_use_the_same_topics(monkeypatch):
    monkeypatch.setattr(B, "ask", lambda p: {"topics": ["study"], "product": "", "audience": ""})
    topics = lambda product, quick: C.post("/api/plan", json={"text": "x", "quick": quick, "set": {"budget": 1_000_000, "product": product, "audience": "hostel girls"}}).json()["memo"]["brief"]["topics"]
    assert topics("sunscreen", True) == topics("sunscreen", False) == ["skincare", "makeup", "haircare"]
    assert topics("zzz", True) == topics("zzz", False) and "study" in topics("zzz", True)
