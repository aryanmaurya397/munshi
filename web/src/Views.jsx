import React, { useEffect, useState } from 'react'
import { ArrowRight } from 'lucide-react'
import { keep, logScale, post, Range, rupees, Seg, TRUST, useLoad } from './parts.jsx'

const Wait = ({ bad }) => <p className="wait" role="status">{bad ? 'I could not work this out just now. Please try again.' : 'Working it out…'}</p>

/* Five real plans for the same brief, then what more or less money would buy. */
export function Options({ brief, adjust, busy }) {
  const [d, bad] = useLoad('options', { brief }), [c] = useLoad('curve', { brief })
  if (!d) return <main className="page"><h1>Other ways to spend it</h1><Wait bad={bad} /></main>
  const ok = d.options.filter((o) => o.creators.length), at = ok.length ? logScale(ok.flatMap((o) => [o.low, o.high])) : null
  return (
    <main className="page">
      <h1>Other ways to spend it</h1>
      <p className="lead">Each row is a full plan for the same {brief.budget_text}. The bars show likely total views on one scale.</p>
      <ul className="styles">
        {d.options.map((o) => (
          <li key={o.name} className={o.name === 'current' ? 'now' : ''}>
            <div><h2>{o.title}</h2><p>{o.text}</p></div>
            {o.creators.length ? <>
              <div className="range">
                <Range {...o} at={at} label={`Likely ${o.low_text} to ${o.high_text} views, middle ${o.mid_text}`} />
                <p className="nums"><span>{o.low_text}</span><strong>{o.mid_text}</strong><span>{o.high_text} views</span></p>
                <p className="small">{o.creators.length} creator{o.creators.length > 1 ? 's' : ''}, {o.posts} posts, {o.spent_text}. About {o.likes_text} likes, {o.per_1000_text} per 1,000 views.{o.checks > 0 && ` ${o.checks} worth checking.`}</p>
              </div>
              {o.name !== 'current' && <button disabled={busy} onClick={() => adjust(o.change, o.title, { back: true })}>Use this</button>}
            </> : <p className="small">No plan fits this style with this budget.</p>}
          </li>
        ))}
      </ul>
      {c && c.points.some((p) => p.mid) && <Curve points={c.points} now={brief.budget} pick={(p) => adjust({ budget: p.budget }, `Budget ${p.budget_text}`, { back: true })} busy={busy} />}
    </main>
  )
}

function Curve({ points, now, pick, busy }) {
  const start = Math.max(0, points.findIndex((p) => p.budget === now)), [i, set] = useState(start)
  useEffect(() => set(start), [start])
  const W = 720, H = 300, L = 8, R = 16, T = 16, B = 34, max = Math.max(...points.map((p) => p.high)), top = points.at(-1).budget
  const x = (p) => L + ((W - L - R) * p.budget) / top, y = (v) => H - B - ((H - B - T) * v) / max
  const line = (k) => points.map((p) => `${x(p)},${y(p[k])}`), p = points[i]
  const move = (e) => { const r = e.currentTarget.getBoundingClientRect(), mx = ((e.clientX - r.left) / r.width) * W; set(points.reduce((b, q, k) => Math.abs(x(q) - mx) < Math.abs(x(points[b]) - mx) ? k : b, 0)) }
  const base = points[start]
  return (
    <section className="curve">
      <h2>What more or less money would buy</h2>
      <p className="read" aria-live="polite"><strong>{p.budget_text}</strong> buys about <strong>{p.mid_text}</strong> views, likely {p.low_text} to {p.high_text}, from {p.creators} creator{p.creators === 1 ? '' : 's'}.
        {i !== start && base.mid > 0 && ` That is ${Math.abs(Math.round((100 * (p.mid - base.mid)) / base.mid))}% ${p.mid >= base.mid ? 'more' : 'fewer'} views for ${Math.abs(Math.round((100 * (p.budget - now)) / now))}% ${p.budget > now ? 'more' : 'less'} money.`}</p>
      <svg viewBox={`0 0 ${W} ${H}`} onPointerMove={move} onPointerDown={move} role="img" aria-label="Expected total views at each budget. The same numbers are in the buttons below.">
        <line x1={L} x2={W - R} y1={H - B} y2={H - B} className="axis" />
        <polygon points={[...line('low'), ...line('high').reverse()].join(' ')} className="c-band" />
        <polyline points={line('mid').join(' ')} className="c-line" />
        <line x1={x(p)} x2={x(p)} y1={T} y2={H - B} className="cross" />
        {points.map((q, k) => <circle key={k} cx={x(q)} cy={y(q.mid)} r={k === i ? 7 : 4} className="c-dot" />)}
      </svg>
      <div className="ticks">{points.map((q, k) => <button key={k} aria-pressed={k === i} onClick={() => set(k)}>{q.budget_text}</button>)}</div>
      {i !== start && <button className="main" disabled={busy} onClick={() => pick(p)}>Plan with {p.budget_text}</button>}
    </section>
  )
}

export const ALL = { topic: '', trust: '', size: '', sort: 'value', code: '', page: 0 }
/* Every creator, ranked for this brief. */
export function Creators({ brief, codes, topics, openCreator, adjust, busy }) {
  const [f, setF] = useState(ALL)
  const [d, bad] = useLoad('creators', { brief, ...f }), set = (k, v) => setF({ ...f, page: 0, [k]: v })
  const pages = d ? Math.ceil(d.total / 30) : 0
  return (
    <main className="page">
      <h1>All creators</h1>
      <p className="lead">Everyone I know who posts about your topics. Prices are simulated unless you enter a real quote.</p>
      <div className="filters">
        <label>Topic<select value={f.topic} onChange={(e) => set('topic', e.target.value)}><option value="">Your topics</option>{topics.map((t) => <option key={t.key} value={t.key}>{t.name} ({t.creators})</option>)}</select></label>
        <label>Size<select value={f.size} onChange={(e) => set('size', e.target.value)}><option value="">Any</option><option value="small">Under 1 lakh</option><option value="mid">1 to 5 lakh</option><option value="big">Over 5 lakh</option></select></label>
        <label>Numbers<select value={f.trust} onChange={(e) => set('trust', e.target.value)}><option value="">Any</option>{Object.entries(TRUST).map(([k, v]) => <option key={k} value={k}>{v}</option>)}</select></label>
        <label>Order by<select value={f.sort} onChange={(e) => set('sort', e.target.value)}><option value="value">Cheapest views</option><option value="views">Most views</option><option value="likes">Most likes per view</option><option value="subscribers">Subscribers</option><option value="price">Lowest price</option></select></label>
        <label>Code<input value={f.code} maxLength="8" placeholder="K-23" onChange={(e) => set('code', e.target.value)} /></label>
      </div>
      {!d ? <Wait bad={bad} /> : d.total === 0 ? <p className="wait">No creator matches these filters. Try any size or another topic.</p> : <>
        <p className="small" role="status">{d.total.toLocaleString('en-IN')} creators</p>
        <div className="scroll"><table className="people">
          <thead><tr><th>Creator</th><th>Topic</th><th className="n">Subscribers</th><th className="n">Views a post</th><th className="n">Likes per 100 views</th><th className="n">Price</th><th className="n">Per 1,000 views</th><th>Numbers</th><th><span className="sr">In your plan</span></th></tr></thead>
          <tbody>{d.rows.map((r) => {
            const inn = codes.includes(r.code)
            return (
              <tr key={r.code} className={inn ? 'in' : ''}>
                <td><button className="code" onClick={() => openCreator(r.code)}>{r.code}</button></td><td>{r.topic}</td><td className="n">{r.subs_text}</td>
                <td className="n" title={`Likely ${r.low_text} to ${r.high_text}`}>{r.mid_text}</td><td className="n">{r.likes}</td><td className="n">{r.price_text}</td><td className="n">{r.per_1000_text}</td>
                <td className={r.trust === 'clear' ? '' : 'flag'}>{TRUST[r.trust]}</td>
                <td>{inn ? 'In plan' : r.trust !== 'hold' && <button className="link" disabled={busy} onClick={() => adjust({ include: [...brief.include, r.code], exclude: brief.exclude.filter((c) => c !== r.code) }, `Added ${r.code}`)}>Add</button>}</td>
              </tr>
            )
          })}</tbody>
        </table></div>
        {pages > 1 && <div className="pager"><button disabled={!f.page} onClick={() => setF({ ...f, page: f.page - 1 })}>Previous</button><span>Page {f.page + 1} of {pages}</span><button disabled={f.page + 1 >= pages} onClick={() => setF({ ...f, page: f.page + 1 })}>Next</button></div>}
      </>}
    </main>
  )
}

const day = (w) => new Date(Date.UTC(2019, 6, 1 + (w - 1) * 7)).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', timeZone: 'UTC' })
export function Calendar({ memo, openCreator }) {
  const last = Math.max(4, ...memo.picks.flatMap((p) => p.weeks)), weeks = Array.from({ length: last }, (_, i) => i + 1)
  const spend = weeks.map((w) => memo.picks.reduce((s, p) => s + (p.weeks.includes(w) ? p.price : 0), 0))
  return (
    <main className="page">
      <h1>When each post goes out</h1>
      <p className="lead">Posts by one creator are two weeks apart, so you can stop early if the first one does badly.</p>
      {memo.picks.length === 0 ? <p className="wait">There are no posts in this plan yet.</p> :
        <div className="scroll"><table className="cal">
          <thead><tr><th>Creator</th>{weeks.map((w) => <th key={w}>Week {w}<small>{day(w)}</small></th>)}</tr></thead>
          <tbody>{memo.picks.map((p) => <tr key={p.code}><th><button className="code" onClick={() => openCreator(p.code)}>{p.code}</button><small>{p.topic}</small></th>
            {weeks.map((w) => <td key={w}>{p.weeks.includes(w) && <span className="slot">{rupees(p.price)}<small>about {p.mid_text} views</small></span>}</td>)}</tr>)}</tbody>
          <tfoot><tr><th>Money out</th>{spend.map((s, i) => <td key={i}>{s ? rupees(s) : 'none'}</td>)}</tr></tfoot>
        </table></div>}
    </main>
  )
}

/* The honest test. */
export function Proof() {
  const [r, bad] = useLoad('results')
  if (!r) return <main className="page"><h1>How good are my guesses?</h1><Wait bad={bad} /></main>
  const m = r.later_posts.models, n = (x) => x.toLocaleString('en-IN'), pc = (x) => `${Math.round(100 * x)}%`
  const llm = Object.entries(r.llm_baseline?.models || {}).filter(([, x]) => x.answered >= 200)
  const who = [['Munshi', 'full'], ['Munshi, without past post views', 'strict'], ["Creator's recent average", 'recent average'], ["Creator's middle recent post", 'recent median']]
  const worst = Math.max(...who.map(([, k]) => m[k].typical_times_off)) - 1
  const sc = Object.entries(r.plan.scenarios), hi = Math.max(1.2, ...sc.map(([, s]) => s.ci[1])) * 1.05, lo = Math.min(.8, ...sc.map(([, s]) => s.ci[0])) * .95, px = (v) => `${(100 * (v - lo)) / (hi - lo)}%`
  const base = r.plan.scenarios['base prices']
  return (
    <main className="page">
      <h1>How good are my guesses?</h1>
      {r.provisional && <p className="cost"><strong>Early numbers.</strong> These come from a small part of the data and will change after the full training.</p>}
      <p className="lead">I learned only from posts up to June 2019. Then I guessed the views of {n(r.later_posts.posts)} later posts by {n(r.later_posts.creators)} creators and checked.</p>

      <section className="proof"><h2>How far off is a typical guess?</h2><p>1 time would be perfect. 2 times means the guess was half or double the real views. Shorter is better.</p>
        <table className="bars"><thead className="sr"><tr><th>Who guesses</th><th>Times off</th></tr></thead><tbody>{who.map(([t, k]) => (
          <tr key={k}><th>{t}</th><td><span className={`b ${k === 'full' ? 'us' : ''}`} style={{ width: `${(70 * (m[k].typical_times_off - 1)) / worst}%` }} /><strong>{m[k].typical_times_off.toFixed(2)}</strong></td></tr>))}</tbody></table>
        <p className="small">View counts were recorded once, in late 2019, so views of older posts include some that came later. The second row is the model without them.</p>
      </section>
      {llm.length > 0 && <section className="proof"><h2>Could an AI chatbot guess just as well?</h2>
        <p>I gave the same posts to Google's Gemini, with rounded numbers and no names.</p>
        {llm.map(([m, x]) => <p key={m}><strong>{m}</strong>, {x.answered} posts: its typical guess was {x.llm.typical_times_off.toFixed(2)} times off, mine {x.ours.typical_times_off.toFixed(2)}. Mine was closer on {pc(x.we_were_closer)} of them{x.error_saved_ci_log[0] > 0 ? '' : ', which is too close to call'}. {pc(x.llm.coverage)} of real results landed in its 80% range, and {pc(x.ours.coverage)} in mine.</p>)}
      </section>}

      <section className="proof"><h2>Do real results land in my range?</h2><p>My range should hold 80% of posts. Over all test posts it held <strong>{pc(m.full.coverage)}</strong>. The line marks 80%.</p>
        <table className="bars"><thead className="sr"><tr><th>Creator size</th><th>Share inside the range</th></tr></thead><tbody>{['10k-50k', '50k-250k', '250k-1M', '1M+'].map((g) => r.later_posts.groups.size.find((x) => x.group === g)).filter(Boolean).map((g) => (
          <tr key={g.group}><th>{g.group.replace('-', ' to ')} subscribers</th><td className="eighty"><span className="b us" style={{ width: `${70 * g.coverage}%` }} /><strong>{pc(g.coverage)}</strong></td></tr>))}</tbody></table>
      </section>

      <section className="proof"><h2>Do my plans beat paying the biggest names?</h2>
        <p>I planned {base.briefs} practice budgets and compared the real views with paying the most-followed creators at the same prices. Right of the line means my plan got more views. The bar shows the likely span.</p>
        <table className="bars"><thead className="sr"><tr><th>Price setting</th><th>Views compared with the most-followed</th></tr></thead><tbody>{sc.map(([k, s]) => (
          <tr key={k}><th>{k[0].toUpperCase() + k.slice(1)}</th><td className="wh"><span className="plot"><span className="one" style={{ left: px(1) }} /><span className="span" style={{ left: px(s.ci[0]), width: `calc(${px(s.ci[1])} - ${px(s.ci[0])})` }} /><span className="pt" style={{ left: px(s.typical_views_vs_most_followed) }} /></span><strong>{s.typical_views_vs_most_followed.toFixed(2)} times</strong></td></tr>))}</tbody></table>
        <p className="small">Prices are simulated, so I tested five price settings.{r.plan.strict && ` With the model that never saw later view counts, base prices give ${r.plan.strict.typical_views_vs_most_followed.toFixed(2)} times.`}</p>
        <p>Most of this gain comes from planning on expected views instead of fame. A simple planner that uses each creator's recent average gets close: my plans got {base.typical_views_vs_recent_average_planner.toFixed(2)} times its views (likely between {base.ci_recent_average[0].toFixed(2)} and {base.ci_recent_average[1].toFixed(2)}).{r.plan.strict && ` My stricter model, which never saw view counts recorded after the planning day, got only ${r.plan.strict.typical_views_vs_recent_average_planner.toFixed(2)} times that planner's views. The simple planner does use those later counts, so that comparison is not equal, but I cannot claim to beat it.`}</p>
      </section>

      <section className="proof"><h2>Do I notice odd numbers?</h2>
        <p>I secretly added a one-week jump in subscribers, with no extra views, to normal creators. I noticed {Object.entries(r.audit.planted_jump_caught).map(([k, v]) => `${pc(v)} of ${k} jumps`).join(', ')}. In normal use I mark {pc(r.audit.shares.check)} of creators as worth checking and put {pc(r.audit.shares.hold)} on hold. A mark is a reason to ask, not an accusation.</p>
        <p>{r.trend.used ? `I also guess which topics will grow faster than others. This beat assuming no change in ${r.trend.earlier_wins} of ${r.trend.earlier_checks} earlier periods. In the final test it was off by ${(100 * r.trend.mae).toFixed(1)}%, against ${(100 * r.trend.mae_no_change).toFixed(1)}% for assuming no change, ${r.trend.mae < r.trend.mae_no_change ? 'so it helped a little' : 'so it did not help'}. I use it only to decide which posts go first.` : 'My topic forecasts did no better than assuming no change, so plans ignore them.'}</p>
      </section>
    </main>
  )
}

/* One creator: estimates, trust, a real quote, and what including them would do. */
export function Creator({ code, brief, draft, adjust, busy }) {
  const [d, setD] = useState(null), [bad, setBad] = useState(false), [q, setQ] = useState(''), key = JSON.stringify(brief)
  useEffect(() => { let ok = true; setBad(false); post('creator', { brief, code }).then((x) => { if (ok) { setD(x); setQ(x.quoted ? String(x.price) : '') } }, () => ok && setBad(true)); return () => { ok = false } }, [code, key])
  if (!d || d.code !== code) return <Wait bad={bad} />
  const at = logScale(d.topics.flatMap((t) => [t.low, t.high])), n = +q.replace(/[,\s₹]/g, ''), good = n >= 1000 && n <= 1e8
  const quote = (e) => { e.preventDefault(); if (good) adjust({ prices: { ...brief.prices, [code]: Math.round(n) } }, `${code} quoted ${rupees(Math.round(n))}`) }
  return (
    <div className="one-creator">
      <p>{d.subs_text} subscribers. Recent posts average {d.recent_text} views, with {d.likes} likes per 100 views.</p>
      {d.trust !== 'clear' && <p className="cost"><strong>{TRUST[d.trust]}.</strong> I saw {d.flags}. This is a reason to ask, not an accusation.</p>}
      <h3>{d.in_plan ? 'In your plan' : 'Why not in your plan'}</h3>
      <p>{d.in_plan ? `${code} is in this plan.` : keep(d.verdict)}</p>
      {draft && <div className="row">
        {d.in_plan ? <button disabled={busy} onClick={() => adjust({ exclude: [...brief.exclude, code], include: brief.include.filter((c) => c !== code) }, `Left out ${code}`)}>Leave out</button>
          : d.trust !== 'hold' && <button className="main" disabled={busy} onClick={() => adjust({ include: [...brief.include, code], exclude: brief.exclude.filter((c) => c !== code) }, `Added ${code}`)}>Add to plan <ArrowRight size={16} /></button>}
      </div>}
      {draft && <form className="quote" onSubmit={quote}>
        <label htmlFor="quote">Price for one post</label>
        <p className="small">{d.quoted ? `You entered ${d.price_text}.` : `I assumed ${d.price_text}, which is simulated.`} If you have a real quote, enter it and I will plan again.</p>
        <div className="row"><input id="quote" inputMode="numeric" value={q} placeholder="45,000" onChange={(e) => setQ(e.target.value)} /><button disabled={busy || !good}>Use this price</button></div>
      </form>}
      <h3>Views to expect from one post</h3>
      {d.topics.map((t) => <div key={t.topic} className="range"><p><strong>{t.topic}</strong> <span className="small">{t.n} posts seen</span></p><Range {...t} at={at} label={`Likely ${t.low_text} to ${t.high_text}, middle ${t.mid_text}`} /><p className="nums"><span>{t.low_text}</span><strong>{t.mid_text}</strong><span>{t.high_text}</span></p></div>)}
      <h3>Ask before you pay</h3>
      <ul>{d.ask.map((x) => <li key={x}>{x}</li>)}</ul>
    </div>
  )
}
