import React, { useEffect, useLayoutEffect, useRef, useState } from 'react'
import { Command } from 'cmdk'
import { Toaster, toast } from 'sonner'
import { Bookmark, CalendarDays, Columns2, Download, FileText, History, Link2, Moon, Plus, Printer, Ruler, Search, SlidersHorizontal, Sun, Users } from 'lucide-react'
import { glide, places, travel } from './moves.js'
import { fetchOnce, keep, post, rupees, Seg, Sheet, Slide } from './parts.jsx'
import Home from './Home.jsx'
import Plan from './Plan.jsx'
import { ALL, Calendar, Creator, Creators, Options, Proof } from './Views.jsx'

const VIEWS = { plan: ['Plan', FileText, 'drawers'], options: ['Options', Columns2, 'lifts'], creators: ['Creators', Users, 'rows'], calendar: ['Calendar', CalendarDays, 'leaves'], proof: ['Proof', Ruler, 'ruler'] }
const SIZES = [['any', 'Any', 0, 0], ['small', 'Under 1 lakh', 0, 1e5], ['mid', '1 to 5 lakh', 1e5, 5e5], ['big', 'Over 5 lakh', 5e5, 0]]

const store = (k, v) => { try { if (v === undefined) return JSON.parse(localStorage.getItem(k)); localStorage.setItem(k, JSON.stringify(v)) } catch { return null } }
const pack = (b) => btoa(String.fromCharCode(...new TextEncoder().encode(JSON.stringify(b)))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '')
const unpack = (s) => JSON.parse(new TextDecoder().decode(Uint8Array.from(atob(s.replace(/-/g, '+').replace(/_/g, '/')), (c) => c.charCodeAt(0))))

export default function App() {
  const [versions, setVersions] = useState([])     // every plan so far: {memo, diff, label, key}
  const [at, setAt] = useState(0)
  const [view, setView] = useState('plan')
  const [stage, setStage] = useState('draft')      // draft, approved, revealed
  const [real, setReal] = useState(null)
  const [text, setText] = useState(''), [reply, setReply] = useState(null), [busy, setBusy] = useState(false)
  const [sheet, setSheet] = useState(null)         // 'adjust', 'history' or {code}
  const [cmd, setCmd] = useState(false)
  const [topics, setTopics] = useState([])
  const [saved, setSaved] = useState(() => store('munshi-plans') || [])
  const [dark, setDark] = useState(() => document.documentElement.dataset.theme === 'dark')
  const working = useRef(false), queue = useRef(Promise.resolve()), latest = useRef(), before = useRef(null), box = useRef(null)
  const v = versions[at], memo = v?.memo, brief = memo?.brief, draft = stage === 'draft'
  latest.current = { versions, at, view }

  const run = async (fn) => {
    if (working.current) return
    working.current = true; setBusy(true)
    try { await fn() } catch { toast.error('I could not reach my books just now. Please try again.') } finally { working.current = false; setBusy(false) }
  }
  const open = (m, move = 'print', to = 'plan') => travel(move, () => { setVersions([{ memo: m, diff: null, label: 'First plan' }]); setAt(0); setView(to); setStage('draft'); setReal(null); setReply(null); setText(''); setSheet(null) })
  const start = (t) => run(async () => {
    setText(t)
    const r = await post('plan', { text: t })
    if (r.ask) { setReply({ text: r.ask }); box.current?.focus(); return }
    await open(r.memo)
  })
  // From the home page: the preview is good enough to open a view; the written plan gets full wording.
  const begin = (body, quick, to) => run(async () => {
    if (to === 'plan') { const r = await post('plan', body); await open(r.memo); return }
    if (to === 'real') {
      const r = await post('reveal', { brief: quick.brief })
      await travel('clock', () => { setVersions([{ memo: quick, diff: null, label: 'First plan' }]); setAt(0); setView('plan'); setReply(null); setReal(r); setStage('revealed') })
      return
    }
    const b = { brief: quick.brief }
    await Promise.race([Promise.all(({ options: [['options', b], ['curve', b]], creators: [['creators', { ...b, ...ALL }]], proof: [['results']] })[to].map((a) => fetchOnce(...a))).catch(() => {}), new Promise((ok) => setTimeout(ok, 900))])
    await open(quick, VIEWS[to][2], to)
  })
  const load = (b) => run(async () => { const r = await post('adjust', { brief: b, to: b }); await open(r.memo) })

  // A shared link holds only the brief; the plan is worked out again from it.
  useEffect(() => {
    post('topics').then(setTopics, () => {})
    if (location.hash.startsWith('#p=')) { try { load(unpack(location.hash.slice(3))) } catch { toast.error('That shared link is damaged.') } }
  }, [])
  useEffect(() => {
    const f = (e) => { if ((e.ctrlKey || e.metaKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); setCmd((o) => !o) } }
    addEventListener('keydown', f); return () => removeEventListener('keydown', f)
  }, [])

  const add = (next) => {
    const { versions, at, view } = latest.current, v = versions[at]
    before.current = view === 'plan' ? places() : null
    // Dragging one slider several times is one step in the history, compared with where it began.
    const same = next.key && v.key === next.key
    const list = same ? versions.slice(0, at) : versions.slice(0, at + 1)
    setVersions([...list, next]); setAt(list.length)
  }
  useLayoutEffect(() => { if (before.current) { glide(before.current); before.current = null } }, [versions, at])

  // Fetch first, so the new page is complete when it moves in; never hold people up for long.
  const NEEDS = { options: () => [['options', { brief }], ['curve', { brief }]], creators: () => [['creators', { brief, ...ALL }]], proof: () => [['results']] }
  const go = async (to) => {
    if (to === view) return
    await Promise.race([Promise.all((NEEDS[to]?.() || []).map((a) => fetchOnce(...a))).catch(() => {}), new Promise((r) => setTimeout(r, 900))])
    travel(VIEWS[to][2], () => setView(to))
  }
  // Changes made quickly one after another wait their turn; none is lost, and each builds on the last.
  const adjust = (change, label, { key, back } = {}) => (queue.current = queue.current.then(async () => {
    while (working.current) await new Promise((r) => setTimeout(r, 30))
    const { versions, at, view } = latest.current, v = versions[at]
    if (!v) return
    await run(async () => {
    const brief = v.memo.brief, from = key && v.key === key ? versions[at - 1].memo.brief : brief
    const r = await post('adjust', { brief: from, to: { ...brief, ...change } })
    if (back) await travel('drawers', () => { add({ memo: r.memo, diff: r.diff, label }); setView('plan') })
    else add({ memo: r.memo, diff: r.diff, label, key })
    setReply({ you: label, text: r.answer })
    if (view !== 'plan' && !back) toast(keep(`${label}. ${r.answer}`))
    })
  }))
  const say = (t) => run(async () => {
    const r = await post('revise', { text: t, brief })
    setReply({ you: t, text: r.answer, swap: r.swap }); setText('')
    if (r.memo) { add({ memo: r.memo, diff: r.diff, label: t }); if (view === 'plan') window.scrollTo({ top: 0, behavior: 'smooth' }); else toast(keep(r.answer)) }
  })
  const visit = (i) => { before.current = view === 'plan' ? places() : null; setAt(i); setReply(null) }
  const reveal = () => run(async () => { const r = await post('reveal', { brief }); await travel('clock', () => { setReal(r); setStage('revealed'); setView('plan') }) })
  const restart = () => { history.replaceState(null, '', location.pathname); travel('halves', () => { setVersions([]); setAt(0); setStage('draft'); setReal(null); setReply(null); setView('plan'); setText('') }) }
  const theme = () => travel('water', () => { const d = !dark; document.documentElement.dataset.theme = d ? 'dark' : 'light'; store('munshi-theme', d ? 'dark' : 'light'); setDark(d) }, true)
  const keepPlan = () => {
    const name = `${brief.product || brief.topic_names[0]}, ${brief.budget_text}`, list = [{ name, brief, mid: memo.mid_text, n: memo.picks.length }, ...saved.filter((s) => JSON.stringify(s.brief) !== JSON.stringify(brief))].slice(0, 12)
    setSaved(list); store('munshi-plans', list); toast('Saved on this device. You will find it on the first page.')
  }
  const share = async () => {
    const url = `${location.origin}${location.pathname}#p=${pack(brief)}`
    try { await navigator.clipboard.writeText(url); toast('Link copied. Anyone who opens it sees this plan.') } catch { history.replaceState(null, '', url); toast('Copying was blocked, so I put the link in the address bar.') }
  }
  const csv = () => {
    const cell = (x) => `"${String(x).replace(/"/g, '""')}"`
    const rows = [['Creator', 'Topic', 'Posts', 'Weeks', 'Price per post (INR)', 'Price type', 'Total (INR)', 'Low views per post', 'Middle views per post', 'High views per post', 'Numbers', 'Reason'],
      ...memo.picks.map((p) => [p.code, p.topic, p.posts, p.weeks.join(' '), p.price, p.quoted ? 'your quote' : 'simulated', p.cost, p.low, p.mid, p.high, p.trust, p.reason])]
    const a = document.createElement('a'); a.href = URL.createObjectURL(new Blob(['\ufeff' + rows.map((r) => r.map(cell).join(',')).join('\r\n')], { type: 'text/csv' })); a.download = 'munshi-plan.csv'; a.click(); setTimeout(() => URL.revokeObjectURL(a.href), 1000)
  }
  const print = () => { if (view === 'plan') window.print(); else travel(null, () => setView('plan')).then(() => window.print()) }
  const submit = (e) => { e.preventDefault(); if (text.trim()) (memo ? say : start)(text.trim()) }
  const acts = memo ? [['Adjust the plan', SlidersHorizontal, () => setSheet('adjust'), !draft], ['Versions so far', History, () => setSheet('history')], ['Save this plan', Bookmark, keepPlan], ['Copy a link', Link2, share], ['Download as a spreadsheet', Download, csv], ['Print or save as PDF', Printer, print], ['New plan', Plus, restart]] : []
  const tidy = <Toaster position="top-center" offset={64} mobileOffset={{ top: 104 }} theme={dark ? 'dark' : 'light'} style={{ '--normal-bg': 'var(--ink)', '--normal-text': 'var(--on)', '--normal-border': 'var(--ink)', fontFamily: 'inherit' }} toastOptions={{ className: 'toast' }} />
  const lamp = <button className="icon" onClick={theme} aria-label={dark ? 'Use light colours' : 'Use dark colours'}>{dark ? <Sun size={20} /> : <Moon size={20} />}</button>

  if (!memo) return <>
    <div className="screen"><Home {...{ busy, start, begin, reply, topics, saved, load, dark, theme, store, box }} look={(m, code) => run(async () => { await open(m, 'rows', 'creators'); setSheet({ code }) })}
      drop={(i) => { const l = saved.filter((_, k) => k !== i); setSaved(l); store('munshi-plans', l) }} /></div>{tidy}
  </>

  const chips = [memo.gave_up[0] && `Why not ${memo.gave_up.at(-1).code}?`, `Cut to ${rupees(Math.max(25000, Math.round(brief.budget * .6 / 5000) * 5000))}`, !brief.cautious && 'Play it safer', brief.max_creators > 3 && 'Fewer creators', !brief.max_subs && 'Only small creators'].filter(Boolean)
  const p = { brief, adjust, busy: busy || !draft, openCreator: (code) => setSheet({ code }) }
  return <>
    <nav className="top" aria-label="Main">
      <p className="brand">Munshi</p>
      <div className="tabs">{Object.entries(VIEWS).map(([k, [t, Icon]]) => <button key={k} aria-current={k === view ? 'page' : undefined} onClick={() => go(k)}><Icon size={17} aria-hidden /><span>{t}</span></button>)}</div>
      <div className="tools">
        <button className="icon" aria-label="Find a creator or action" title="Find (Ctrl K)" onClick={() => setCmd(true)}><Search size={20} /></button>
        <button className="icon wide-only" aria-label={`Versions so far, ${versions.length}`} title="Versions" onClick={() => setSheet('history')}><History size={20} /></button>
        <button className="icon wide-only" aria-label="Save this plan" title="Save" onClick={keepPlan}><Bookmark size={20} /></button>
        <button className="icon wide-only" aria-label="Copy a link" title="Copy a link" onClick={share}><Link2 size={20} /></button>
        {lamp}
        <button className="icon wide-only" aria-label="New plan" title="New plan" onClick={restart}><Plus size={20} /></button>
      </div>
    </nav>
    <div className="screen">
      {view === 'plan' && <Plan memo={memo} diff={v.diff} stage={stage} real={real} say={say} busy={busy} openCreator={p.openCreator} />}
      {view === 'options' && <Options {...p} />}
      {view === 'creators' && <Creators {...p} codes={memo.picks.map((x) => x.code)} topics={topics} />}
      {view === 'calendar' && <Calendar memo={memo} openCreator={p.openCreator} />}
      {view === 'proof' && <Proof />}
    </div>

    <div className="bar"><div className="inner">
      {draft ? <>
        {reply ? <div className="reply" role="status">
          {reply.you && <p className="you">{keep(reply.you)}</p>}<p>{keep(reply.text)}</p>
          {reply.swap && <button className="link" disabled={busy} onClick={() => say(`Include ${reply.swap}`)}>Use {keep(reply.swap)} anyway</button>}
          {at > 0 && !reply.swap && <button className="link" onClick={() => visit(at - 1)}>Undo</button>}
          <button className="link" onClick={() => setReply(null)}>Close</button>
        </div> : <div className="chips">{chips.map((c) => <button key={c} disabled={busy} onClick={() => say(c)}>{keep(c)}</button>)}</div>}
        <form onSubmit={submit}>
          <label htmlFor="push" className="sr">Push back on this plan</label>
          <input id="push" value={text} maxLength="400" autoComplete="off" onChange={(e) => setText(e.target.value)} placeholder="Push back in your own words" />
          <button disabled={busy || !text.trim()}>{busy ? 'Thinking…' : 'Send'}</button>
          <button type="button" onClick={() => setSheet('adjust')}><SlidersHorizontal size={17} aria-hidden /> Adjust</button>
          <button type="button" className="main" disabled={busy || !memo.picks.length} onClick={() => { setStage('approved'); setReply(null); setSheet(null) }}>Approve</button>
        </form>
      </> : stage === 'approved' ? <div className="next"><p>Approved. These posts are in the past, so you can see how they really did.</p><div><button onClick={() => setStage('draft')}>Keep editing</button><button className="main" disabled={busy} onClick={reveal}>Fast-forward 3 months</button></div></div>
        : <div className="next"><p>Misses are shown as they are.</p><div><button onClick={() => travel('drawers', () => { setStage('draft'); setReal(null) })}>Back to July</button><button className="main" onClick={restart}>Start a new plan</button></div></div>}
    </div></div>

    <Sheet open={sheet === 'adjust'} onClose={() => setSheet(null)} title="Adjust the plan" text="Every change makes a new plan straight away.">
      <Adjust brief={brief} topics={topics} adjust={adjust} memo={memo} diff={v.diff} busy={busy} />
    </Sheet>
    <Sheet open={sheet === 'history'} onClose={() => setSheet(null)} title="Versions so far" text="Choose any version to go back to it.">
      <ol className="history">{versions.map((x, i) => <li key={i}><button aria-current={i === at} disabled={!draft} onClick={() => { visit(i); setSheet(null) }}><strong>{keep(x.label)}</strong><span>{x.memo.picks.length} creators, {x.memo.spent_text}, about {x.memo.mid_text} views</span></button></li>)}</ol>
    </Sheet>
    <Sheet open={!!sheet?.code} onClose={() => setSheet(null)} title={keep(`Creator ${sheet?.code || ''}`)} text="What I know from their public numbers.">
      {sheet?.code && <Creator code={sheet.code} {...p} draft={draft} />}
    </Sheet>
    <Finder open={cmd} setOpen={setCmd} brief={brief} acts={acts} go={go} openCreator={p.openCreator} />
    {tidy}
  </>
}

function Adjust({ brief: b, topics, adjust, memo, diff, busy }) {
  const steps = [25e3, 5e4, 75e3, 1e5, 15e4, 2e5, 3e5, 4e5, 5e5, 6e5, 8e5, 1e6, 125e4, 15e5, 2e6, 25e5, 3e6, 4e6, 5e6, 75e5, 1e7, 2e7, 5e7, 1e8]
  const near = (v) => steps.reduce((k, s, i) => Math.abs(Math.log(s / v)) < Math.abs(Math.log(steps[k] / v)) ? i : k, 0)
  const size = SIZES.find(([, , lo, hi]) => lo === b.min_subs && hi === b.max_subs)?.[0]
  const flip = (t) => { const on = b.topics.includes(t), next = on ? b.topics.filter((x) => x !== t) : [...b.topics, t]; if (next.length && next.length < 4) adjust({ topics: next }, `${on ? 'Dropped' : 'Added'} ${topics.find((x) => x.key === t)?.name}`) }
  const quotes = Object.entries(b.prices)
  return (
    <div className="adjust" aria-busy={busy}>
      <p className="live" role="status"><strong>{memo.picks.length} creators, about {memo.mid_text} views</strong> {diff ? keep(diff.cost) : `Likely ${memo.low_text} to ${memo.high_text}.`}</p>
      <Slide label="Budget" value={b.budget} min={0} max={steps.length - 1} step={1} from={near} to={(i) => steps[i]} show={rupees} onRest={(x) => x !== b.budget && adjust({ budget: x }, `Budget ${rupees(x)}`, { key: 'budget' })} />
      <Slide label="Most creators" value={b.max_creators} min={1} max={10} step={1} show={(x) => x} onRest={(x) => adjust({ max_creators: x }, `Up to ${x} creators`, { key: 'max' })} />
      <Slide label="Most for one creator" value={Math.round(b.creator_cap * 100)} min={10} max={100} step={5} show={(x) => `${x}% of budget`} onRest={(x) => adjust({ creator_cap: x / 100 }, `At most ${x}% for one creator`, { key: 'cap' })} />
      <Seg label="I want" value={b.goal} options={[['reach', 'Most views'], ['engagement', 'Most likes']]} onChange={(x) => adjust({ goal: x, goal_stated: true }, x === 'reach' ? 'Go for views' : 'Go for likes')} />
      <Seg label="Posts by each creator, at most" value={b.max_posts} options={[[1, '1'], [2, '2'], [3, '3']]} onChange={(x) => adjust({ max_posts: x }, `At most ${x} each`)} />
      <Seg label="Creator size, in subscribers" value={size} options={SIZES.map(([k, t]) => [k, t])} onChange={(k) => { const s = SIZES.find((x) => x[0] === k); adjust({ min_subs: s[2], max_subs: s[3] }, `Size: ${s[1].toLowerCase()}`) }} />
      <Seg label="How careful" value={b.cautious} options={[[false, 'Balanced'], [true, 'Plan on low estimates']]} onChange={(x) => adjust({ cautious: x }, x ? 'Play it safe' : 'Balanced')} />
      <fieldset className="seg topics"><legend>Topics, up to 3</legend><div>{topics.map((t) => <button type="button" key={t.key} aria-pressed={b.topics.includes(t.key)} disabled={!b.topics.includes(t.key) && b.topics.length > 2} onClick={() => flip(t.key)}>{t.name}</button>)}</div></fieldset>
      {(b.include.length + b.exclude.length + quotes.length > 0) && <section><h3>Your own rules</h3><ul className="rules">
        {b.include.map((c) => <li key={c}>{keep(c)} must be in <button className="link" onClick={() => adjust({ include: b.include.filter((x) => x !== c) }, `${c} no longer required`)}>Undo</button></li>)}
        {b.exclude.map((c) => <li key={c}>{keep(c)} left out <button className="link" onClick={() => adjust({ exclude: b.exclude.filter((x) => x !== c) }, `${c} allowed again`)}>Undo</button></li>)}
        {quotes.map(([c, x]) => <li key={c}>{keep(c)} costs {rupees(x)} <button className="link" onClick={() => { const { [c]: _, ...rest } = b.prices; adjust({ prices: rest }, `Removed the quote for ${c}`) }}>Undo</button></li>)}
      </ul></section>}
    </div>
  )
}

function Finder({ open, setOpen, brief, acts, go, openCreator }) {
  const [q, setQ] = useState(''), [rows, setRows] = useState([])
  const code = q.trim().toUpperCase().match(/^[A-Z]-?\d{0,3}$/) ? q.trim().toUpperCase().replace(/^([A-Z])(\d)/, '$1-$2') : ''
  useEffect(() => { if (!open) setQ('') }, [open])
  useEffect(() => {
    if (!open || !code) { setRows([]); return }
    let ok = true
    post('creators', { brief, code, sort: 'views' }).then((d) => ok && setRows(d.rows.slice(0, 6)), () => {})
    return () => { ok = false }
  }, [code, open])
  const then = (f) => () => { setOpen(false); setTimeout(f, 60) }
  return (
    <Command.Dialog open={open} onOpenChange={setOpen} label="Find a creator or action" overlayClassName="veil" contentClassName="finder">
      <Command.Input value={q} onValueChange={setQ} placeholder="A creator code, a page or an action" />
      <Command.List>
        <Command.Empty>Nothing matches. Try a code such as K-23.</Command.Empty>
        {rows.length > 0 && <Command.Group heading="Creators">{rows.map((r) => <Command.Item key={r.code} value={`${r.code} ${q}`} onSelect={then(() => openCreator(r.code))}><Users size={17} /> {r.code}<small>{r.topic}, {r.subs_text} subscribers</small></Command.Item>)}</Command.Group>}
        <Command.Group heading="Pages">{Object.entries(VIEWS).map(([k, [t, Icon]]) => <Command.Item key={k} value={t} onSelect={then(() => go(k))}><Icon size={17} /> {t}</Command.Item>)}</Command.Group>
        <Command.Group heading="Actions">{acts.filter((x) => !x[3]).map(([t, Icon, f]) => <Command.Item key={t} value={t} onSelect={then(f)}><Icon size={17} /> {t}</Command.Item>)}</Command.Group>
      </Command.List>
    </Command.Dialog>
  )
}
