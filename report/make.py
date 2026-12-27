"""Builds report/report.html from data/results.json and the live planner, so no figure is typed by hand.
python -m report.make, then print report.html to PDF (report/pdf.cjs)."""
import html
import json
from pathlib import Path

from fastapi.testclient import TestClient

from api import index

HERE = Path(__file__).resolve().parent
R = json.loads((HERE.parent / "data" / "results.json").read_text())
C = TestClient(index.app)
call = lambda path, body: C.post("/api/" + path, json=body).json()
pc = lambda x: "over 99%" if 0.99 < x < 1 else f"{100 * x:.0f}%"
x2 = lambda v: f"{v:.2f}"
e = html.escape


def bars(rows, top, show):
    return "<table class=bars>" + "".join(f"<tr><th>{n}</th><td><i class='{'us' if us else ''}' style='width:{72 * v / top:.1f}%'></i> {show(v)}</td></tr>" for n, v, us in rows) + "</table>"


def example():
    """One plan, one pushback, and one creator the agents disagree about."""
    m = call("plan", {"text": "Launching a sunscreen for college students, ₹10 lakh"})["memo"]
    cut = call("revise", {"brief": m["brief"], "text": "Cut the budget to ₹6,00,000"})
    why = [g for g in m["gave_up"] if "I tried them" in g["text"]][0]
    for name in index.NAMES.values():
        q = call("plan", {"text": name, "quick": True, "set": {"budget": 1_000_000, "product": name}}).get("memo")
        flagged = [p for p in q["picks"] if p["trust"] == "check"] if q else []
        if flagged:
            return m, cut, why, name, flagged[0]
    raise SystemExit("no flagged creator found for the example")


def main():
    L, P, G = R["later_posts"], R["plan"], R["llm_baseline"]["models"]
    M, base, strict = L["models"], P["scenarios"]["base prices"], P["strict"]
    ratios = [s["typical_views_vs_most_followed"] for s in P["scenarios"].values()]
    inside = [s["real_total_inside_plan_range"] for s in P["scenarios"].values()]
    topics = sorted(L["groups"]["topic"], key=lambda t: t["coverage"])
    size = {g["group"]: g for g in L["groups"]["size"]}
    hist = {g["group"]: g for g in L["groups"]["history on topic"]}
    T, A, S = R["trend"], R["audit"], R["sample"]
    lite, flash = G["gemini-3.5-flash-lite"], G["gemini-3.5-flash"]
    memo, cut, why, topic, odd = example()
    beats = sum(t["mae_log"] < t["mae_recent_median"] for t in topics)
    names = {"base prices": "Base prices", "half price": "All prices halved", "double price": "All prices doubled", "big creators cheaper": "Big creators cheaper", "big creators dearer": "Big creators dearer"}
    trow = lambda *c: "<tr>" + "".join(f"<td>{x}</td>" for x in c) + "</tr>"
    page = f"""<!doctype html><html lang=en><meta charset=utf-8><title>Munshi: report for EnCode, Spend It Right</title><style>
@font-face{{font-family:J;src:url(../web/public/fonts/plus-jakarta-sans-latin-wght-normal.woff2);font-weight:200 800;unicode-range:U+0-FF,U+2000-206F}}
@font-face{{font-family:J;src:url(../web/public/fonts/plus-jakarta-sans-latin-ext-wght-normal.woff2);font-weight:200 800;unicode-range:U+100-2AF,U+20A0-20C0}}
@page{{size:A4;margin:15mm 17mm}}*{{box-sizing:border-box;margin:0}}body{{font:9.6pt/1.5 J,sans-serif;color:#171717}}
h1{{font-size:25pt;line-height:1.1;letter-spacing:-.02em}}h2{{font-size:14pt;margin:15pt 0 5pt;letter-spacing:-.01em;break-after:avoid}}h3{{font-size:10pt;margin:9pt 0 2pt;break-after:avoid}}
p+p{{margin-top:5pt}}.lead{{font-size:11.5pt;margin:8pt 0 10pt;max-width:150mm}}ul,ol{{padding-left:14pt}}li{{margin:2pt 0}}.soft{{color:#5c5c5a;font-size:8.6pt}}
.new{{break-before:page;margin-top:0}}img{{width:100%;display:block;border:1px solid #e0e0de}}.two{{display:grid;grid-template-columns:1fr 1fr;gap:7mm}}
table{{border-collapse:collapse;width:100%;margin:5pt 0;break-inside:avoid}}td,th{{text-align:left;padding:3.5pt 8pt 3.5pt 0;border-bottom:.6pt solid #e0e0de;vertical-align:top}}th{{font-weight:700}}
.bars th{{width:42%;font-weight:500}}.bars td,.bars th{{border:0;padding:2pt 6pt 2pt 0;vertical-align:middle}}.bars i{{display:inline-block;height:9pt;background:#c4c4c1;border-radius:0 2pt 2pt 0;vertical-align:middle;margin-right:4pt}}.bars i.us{{background:#1d5a48}}
.key td:first-child{{font-size:17pt;font-weight:700;color:#1d5a48;white-space:nowrap;width:31mm;line-height:1.2}}figcaption{{font-size:8.4pt;color:#5c5c5a;margin-top:3pt}}.quote{{background:#f5f5f4;padding:7pt 9pt;margin:5pt 0;break-inside:avoid}}</style>

<h1>Munshi</h1>
<p class=lead>Say what you are launching and what you can spend. Munshi writes a one-page plan: which creators to back, how much to pay each, and how many views to expect.</p>
<p class=soft>Report for EnCode, “Spend It Right”. Live prototype: munshi-iota.vercel.app</p>
<table class=key>
<tr><td>{x2(M['full']['typical_times_off'])} times</td><td>How far off a typical guess is, on {L['posts']:,} later posts by {L['creators']:,} creators. The creator’s own recent average is {x2(M['recent average']['typical_times_off'])} times off.</td></tr>
<tr><td>{pc(M['full']['coverage'])}</td><td>Share of real results that landed inside our 80% range.</td></tr>
<tr><td>{x2(base['typical_views_vs_most_followed'])} times</td><td>Real views of our picks against the most-followed creators, for the same budget and the same simulated prices.</td></tr>
<tr><td>{x2(base['typical_views_vs_recent_average_planner'])} times</td><td>Real views against a simple planner that uses each creator’s recent average. This gain is small, and we say so.</td></tr></table>

<h2>One manager, one page</h2>
<div class=two><figure><img src=img/home.png><figcaption>The start is a sentence. Any underlined word can be changed, or the manager types their own.</figcaption></figure>
<figure><img src=img/plan.png><figcaption>The answer is a written recommendation, not a list of search results.</figcaption></figure></div>
<p style="margin-top:7pt">For “Launching a sunscreen for college students, ₹10 lakh”, Munshi answers: <b>{e(memo['headline'])}</b> {e(memo['summary'])} The manager can then push back in plain words:</p>
<ul><li><b>“Why not {why['code']}?”</b> Munshi puts that creator in, plans again, and reports what it found: “{e(why['text'].split('subscribers. ')[1])}”</li>
<li><b>“Cut the budget to ₹6,00,000.”</b> “{e(cut['answer'])}” Changed lines are marked, and every version can be undone.</li>
<li><b>One question, only when it matters.</b> {e(memo['question']['text']) if memo['question'] else 'Munshi asks about the goal only if the answer would change the plan.'}</li>
<li><b>After approval, the real results.</b> The app treats 1 July 2019 as today. It can jump three months ahead and show what the same creators’ next posts really got, misses included.</li></ul>

<h2 class=new>How it is built</h2>
<table><tr><th>Part</th><th>What it does</th><th>How it shapes the plan</th></tr>
{trow('<b>Influencer Intel</b>', 'LightGBM models that guess a low, middle and high number of views for a post', 'Decides who is picked, how many posts and what to expect')}
{trow('<b>Trend Scout</b>', 'Ridge regression on each topic’s recent growth and the same weeks last year', 'Decides only which posts go first')}
{trow('<b>Campaign Auditor</b>', 'Readable rules plus an Isolation Forest on weekly numbers', 'Marks each creator clear, check or hold')}
{trow('<b>Planner</b>', 'Finds the best mix of creators and posts inside the budget', 'The same code runs in the app and in the tests')}
{trow('<b>Language model</b>', 'Gemini, on the free tier. Reads the request and smooths the wording', 'Never supplies a number. Without it, rules and templates take over')}</table>
<p>The models run once, offline. The live app only reads small files of predictions, so an answer needs no model server. If the predictions change, the plan changes; a test checks this.</p>
<h3>When the agents disagree</h3>
<p>One fixed rule settles it. A <b>clear</b> creator is planned near the middle estimate, leaning a quarter of the way to the low one. A creator to <b>check</b> gets one post at most, 15% of the budget at most, and is judged on the low estimate only. A creator on <b>hold</b> is left out until they share their own audience figures. A growing topic never cancels a warning. For example, in a plan for {e(topic.lower() if topic != 'DIY and crafts' else topic)}, Munshi still backs {odd['code']} for {odd['cost_text']}, and tells the manager:</p>
<p class=quote>“{e(odd['reason'])}”</p>
<h3>Keeping the language model honest</h3>
<p>The model never writes a figure. Each number is locked together with its words, such as “30% fewer views”, and the model must return the locked piece untouched. Extra digits, number words, missing warnings and accusations are rejected, and the plain template is used. We added the lock after a live test in which the model swapped two correct numbers inside one sentence.</p>

<h2>Data</h2>
<p>We used YouNiverse (Ribeiro and West, CC BY 4.0), a public research dataset of English-language YouTube channels with weekly subscriber and view counts up to September 2019. We took the first 2 GB of its video file, which lists channels in random order. That gave {S['creators']:,} of {S['of']:,} channels. Category shares differ from the full list by at most {S['largest_gap_category']} points, and size shares by at most {S['largest_gap_size']}.</p>
<ul><li>We kept 16.7 lakh posts out of 1.07 crore read, and sorted them into 45 consumer topics using titles and tags.</li>
<li>Creators appear only as random codes. No names, titles or links are in the app, the code or this report. The language model never sees them either.</li>
<li><b>Creator prices are simulated.</b> No public price list exists, so price follows subscriber count: about ₹5,000 at 10,000 subscribers, ₹30,000 at 1 lakh and ₹1.6 lakh at 10 lakh. A manager can type in a real quote, which replaces it.</li></ul>

<h2 class=new>The model</h2>
<p>We stood at the start of each month from July 2018 to July 2019 and used what each creator’s record looked like then to guess the views of their posts in the next three months. We trained on posts up to May 2019 (9.1 lakh examples), used June to set the width of the range, and tested on July to September. Three models guess the low, middle and high values. The inputs are subscribers and their growth, weekly views, posting pace, topic, format, usual length, the topic’s growth, and how the creator’s earlier posts did.</p>
<p><b>One field was recorded later.</b> The dataset counted each video’s views once, in October and November 2019. A creator’s older posts therefore include some views from after our planning day. So we trained two versions. The <b>full</b> model uses those counts and runs the app. The <b>strict</b> model uses only numbers known on the day. We report both.</p>

<h2>Check 1 and 2: later posts, against simple baselines</h2>
<p>1 time would be perfect. 2 times means the guess was half or double the real views. Shorter is better.</p>
{bars([('Munshi, full', M['full']['typical_times_off'], 1), ('Munshi, strict', M['strict']['typical_times_off'], 1), ('Creator’s recent average', M['recent average']['typical_times_off'], 0), ('Creator’s middle recent post', M['recent median']['typical_times_off'], 0)], 2.6, lambda v: x2(v) + ' times')}
<ul><li>The full model cuts the average error by {pc(M['full']['vs recent average']['error_cut'])} against the recent average, and by {pc(M['full']['vs recent median']['error_cut'])} against the middle recent post, which is a much stronger baseline. It beat that stronger baseline in {beats} of {len(topics)} topic groups.</li>
<li>Both baselines also use the later view counts, and the strict model does not. On those unequal terms the strict model has {pc(M['strict']['vs recent average']['error_cut'])} less average error than the recent average, but a slightly worse typical guess, and it clearly loses to the middle recent post.</li></ul>
<h3>Against a language model’s guess</h3>
<p>Two Gemini models got the same facts for 300 random test posts, one per creator, as rounded numbers without names.</p>
<table><tr><th>Same 300 posts</th><th>Typical guess off by</th><th>Real results inside its 80% range</th><th>Munshi was closer on</th></tr>
{trow('<b>Munshi, full</b>', '<b>' + x2(lite['ours']['typical_times_off']) + ' times</b>', '<b>' + pc(lite['ours']['coverage']) + '</b>', '')}
{trow('Gemini 3.5 Flash-Lite', x2(lite['llm']['typical_times_off']) + ' times', pc(lite['llm']['coverage']), pc(lite['we_were_closer']) + ' of posts')}
{trow('Gemini 3.5 Flash', x2(flash['llm']['typical_times_off']) + ' times', pc(flash['llm']['coverage']), pc(flash['we_were_closer']) + ' of posts')}</table>
<p>The larger gap is in confidence: the language models’ ranges are far too narrow. Newer Gemini models did not answer in time on the free tier, so they are not in this test.</p>

<h2>Check 3: is an 80% range really 80%?</h2>
<p>Close, but slightly too narrow: {pc(M['full']['coverage'])} of real results fell inside, {pc(M['full']['below'])} fell below and {pc(M['full']['above'])} above. The ranges are also wide. The high end is typically {M['full']['width_times']:.0f} times the low end, because single posts are hard to predict.</p>
{bars([(f'{n} subscribers', size[n]['coverage'], 1) for n in ('10k-50k', '50k-250k', '250k-1M', '1M+')] + [('No earlier posts on the topic', hist['none']['coverage'], 1), ('5 or more earlier posts on it', hist['5+ posts']['coverage'], 1)], 1, pc)}
<p>It is weakest where the creator has never posted on the topic, and for {e(topics[0]['group'])} ({pc(topics[0]['coverage'])}) and {e(topics[1]['group'])} ({pc(topics[1]['coverage'])}). The app only suggests creators with at least three earlier posts on a topic, and says so when it has seen fewer than eight.</p>

<h2>Check 4: does the plan do better?</h2>
<p>We wrote {base['briefs']} test campaigns: {P['topics']} topics at ₹3 lakh, ₹10 lakh and ₹25 lakh. For each one we compared the real July to September views of our picks with those of the most-followed creators, on the same budget and prices. Prices are simulated, so we repeated the test with four other price settings.</p>
<table><tr><th>Price setting (simulated)</th><th>Views against most-followed</th><th>Likely range</th><th>Our plan won</th><th>Against recent-average planner</th></tr>
{''.join(trow(names[k], '<b>' + x2(s['typical_views_vs_most_followed']) + ' times</b>', f"<nobr>{x2(s['ci'][0])} to {x2(s['ci'][1])}</nobr>", pc(s['wins']), x2(s['typical_views_vs_recent_average_planner']) + ' times') for k, s in P['scenarios'].items())}
{trow('Base prices, strict model', '<b>' + x2(strict['typical_views_vs_most_followed']) + ' times</b>', f"<nobr>{x2(strict['ci'][0])} to {x2(strict['ci'][1])}</nobr>", pc(strict['wins']), x2(strict['typical_views_vs_recent_average_planner']) + ' times')}</table>
<ul><li>Planning on expected views instead of fame brings {x2(min(ratios))} to {x2(max(ratios))} times the views. This holds at every price setting we tried.</li>
<li>Most of that gain does not need our model. A planner that simply uses each creator’s recent average gets almost the same views. What our model adds is a small gain, a tested range, and a reason for each pick.</li>
<li>With the strict model, our plans get {x2(strict['typical_views_vs_recent_average_planner'])} times the views of that simple planner, which still uses the later counts. We cannot claim to beat it without them.</li>
<li>The real total landed inside the plan’s own range in {pc(min(inside))} to {pc(max(inside))} of campaigns.</li></ul>

<h2>The two helper agents</h2>
<p><b>Trend Scout did not pass its final test.</b> It beat “no change” in {T['earlier_wins']} of {T['earlier_checks']} earlier periods. In July and August 2019 it was off by {100 * T['mae']:.1f}%, against {100 * T['mae_no_change']:.1f}% for assuming no change. So it may only suggest which posts go first, and never changes who is picked.</p>
<p><b>Campaign Auditor catches big jumps, not small ones.</b> There is no public list of creators with inflated numbers, so we planted sudden subscriber jumps in clean records. It caught {pc(A['planted_jump_caught']['20%'])} of 20% jumps, but only {pc(A['planted_jump_caught']['10%'])} of 10% jumps. It marks {pc(A['shares']['check'])} of creators to check and {pc(A['shares']['hold'])} as hold. A mark is a reason to ask, not an accusation.</p>

<h2>What this cannot tell you</h2>
<ul><li><b>Paid posts.</b> We learned from ordinary posts. A sponsored post may do worse.</li>
<li><b>Who is watching.</b> The data has no viewer age or country. We cannot confirm that viewers are Indian college students, so the memo tells the manager to ask for audience figures.</li>
<li><b>Sales.</b> We predict views and likes, not purchases.</li>
<li><b>Today’s YouTube.</b> The data ends in 2019, before Shorts. A real launch would need fresh data and new training.</li>
<li><b>Channels that disappeared.</b> The dataset lists channels that still existed in late 2019 with at least 10,000 subscribers, which may flatter the results.</li>
<li><b>Real costs.</b> Prices are simulated. The price settings above show how much this matters.</li></ul>
<h2 class=new>From a pushback to the real results</h2>
<div class=two><figure><img src=img/cut.png><figcaption>After “Cut the budget to ₹6,00,000”, the memo says what changed and what it costs.</figcaption></figure>
<figure><img src=img/real.png><figcaption>Three months later: each dot is a real post, shown against the range we gave.</figcaption></figure></div>
<h2>Reproducing the results</h2>
<p>The README lists the commands. One command each downloads the data, cleans it, trains the models, builds the app’s files and runs the four checks. The random choices are fixed. We ran the last two steps twice and got identical files. Training took about five minutes on an 8-core laptop with 7 GB of memory. The language model comparison can vary, because Gemini’s answers can vary.</p>
<h2>What we would do next</h2>
<ol><li>Collect view counts on a fixed day after each post, which removes the need for two models.</li><li>Use real quotes and sponsored results from a brand’s past campaigns.</li><li>Watch managers use it, and fix the questions they still have after reading the memo.</li></ol>
<h2>Sources</h2>
<p>M. Horta Ribeiro and R. West, YouNiverse: Large-Scale Channel and Video Metadata from English-Speaking YouTube, zenodo.org/records/4650046, CC BY 4.0. Software: LightGBM, scikit-learn, Polars, FastAPI, React. Font: Plus Jakarta Sans (OFL).</p></html>"""
    (HERE / "report.html").write_text(page)


if __name__ == "__main__":
    main()
