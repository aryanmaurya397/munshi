import React, { useEffect, useRef, useState } from 'react'
import { ArrowRight, Moon, Search, Sun } from 'lucide-react'
import { fetchOnce, post, rupees, Slide } from './parts.jsx'

/* Home joins two layouts from "100 ideas": 6, the home is a paragraph, and 4, tiles that grow when they matter. */
const STEPS = [25e3, 5e4, 1e5, 2e5, 3e5, 4e5, 5e5, 6e5, 8e5, 1e6, 15e5, 2e6, 25e5, 3e6, 5e6, 75e5, 1e7, 2e7, 5e7, 1e8]
const near = (v) => STEPS.reduce((k, s, i) => Math.abs(s - v) < Math.abs(STEPS[k] - v) ? i : k, 0)
const PICK = {
  product: { list: ['sunscreen', 'wireless earbuds', 'protein bars', 'a budgeting app', 'sneakers', 'coffee', 'a phone', 'an exam course', 'a travel bag', 'toys'], free: 'Something else you sell' },
  audience: { list: ['college students', 'young professionals', 'gamers', 'new parents', 'people who work out', 'everyone'], free: 'Someone else' },
  goal: { list: [['reach', 'the most views'], ['engagement', 'the most likes']] },
  size: { list: [['any', 'creators of any size'], ['small', 'only small creators'], ['mid', 'only mid-size creators'], ['big', 'only big names']] },
  care: { list: [['no', 'balance risk and reward'], ['yes', 'play it safe']] },
}
const SIZE = { any: [0, 0], small: [0, 1e5], mid: [1e5, 5e5], big: [5e5, 0] }
const word = (k, v) => k === 'budget' ? rupees(v) : typeof PICK[k].list[0] === 'string' ? v : PICK[k].list.find((x) => x[0] === v)[1]

export default function Home({ busy, start, begin, look, reply, topics, saved, load, drop, dark, theme, store, box }) {
  const [s, setS] = useState(() => ({ product: 'sunscreen', audience: 'college students', budget: 1e6, goal: 'reach', size: 'any', care: 'no', ...store('munshi-sentence') }))
  const [open, setOpen] = useState(null), [own, setOwn] = useState(''), [memo, setMemo] = useState(null), [ask, setAsk] = useState(''), [fetching, setFetching] = useState(false)
  const [info, setInfo] = useState(null), [code, setCode] = useState(''), [miss, setMiss] = useState('')

  const body = { text: `Launching ${s.product} for ${s.audience}, ₹${s.budget}`, set: { budget: s.budget, goal: s.goal, goal_stated: !!s.touched, min_subs: SIZE[s.size][0], max_subs: SIZE[s.size][1], cautious: s.care === 'yes', product: s.product.slice(0, 60), audience: s.audience === 'everyone' ? '' : s.audience.slice(0, 60) } }
  const key = JSON.stringify(body)
  useEffect(() => {
    let ok = true
    setFetching(true)
    const t = setTimeout(() => fetchOnce('plan', { ...body, quick: true }).then((r) => { if (ok) { setMemo(r.memo || null); setAsk(r.ask || ''); setFetching(false) } }, () => { if (ok) { setMemo(null); setAsk('I could not reach my books just now.'); setFetching(false) } }), 200)
    store('munshi-sentence', s)
    return () => { ok = false; clearTimeout(t) }
  }, [key])
  useEffect(() => { post('home').then(setInfo, () => {}) }, [])
  const set = (k, v, close = true) => { setS((x) => ({ ...x, [k]: v, ...(k === 'goal' && { touched: true }) })); if (close) setOpen(null) }

  const W = ({ k }) => <button type="button" className="word" aria-expanded={open === k} aria-controls="band" onClick={() => setOpen(open === k ? null : k)}>{word(k, s[k])}</button>
  const band = (keys) => keys.includes(open) && <Band key={open} k={open} s={s} set={set} />
  const find = async (e) => {
    e.preventDefault()
    const c = code.trim().toUpperCase().replace(/^([A-Z])\s?-?(\d)/, '$1-$2')
    if (!c || !memo) return
    try { await post('creator', { brief: memo.brief, code: c }); setMiss(''); look(memo, c) } catch { setMiss(`I have no creator called ${c}.`) }
  }
  const ready = memo && memo.picks.length > 0 && !busy, go = (view) => () => begin(body, memo, view)
  return (
    <main className="home">
      <div className="lane first">
        <section className="tile lead-tile">
          <header><p className="brand">Munshi</p><button className="icon" onClick={theme} aria-label={dark ? 'Use light colours' : 'Use dark colours'}>{dark ? <Sun size={20} /> : <Moon size={20} />}</button></header>
          <h1 className="sr">Tell Munshi what you are launching</h1>
          <div className="para">
            <p>I am launching {W({ k: 'product' })} for {W({ k: 'audience' })}.</p>{band(['product', 'audience'])}
            <p>I can spend {W({ k: 'budget' })} and I want {W({ k: 'goal' })}.</p>{band(['budget', 'goal'])}
            <p>Use {W({ k: 'size' })}, and {W({ k: 'care' })}.</p>{band(['size', 'care'])}
          </div>
          <form className="own" onSubmit={(e) => { e.preventDefault(); if (own.trim()) start(own.trim()) }}>
            <label htmlFor="goal" className="sr">Or say it in your own words</label>
            <input id="goal" ref={box} value={own} maxLength="600" autoComplete="off" placeholder="Or type it in your own words" onChange={(e) => setOwn(e.target.value)} />
            <button className="icon" disabled={busy || !own.trim()} aria-label="Write a plan from my words"><ArrowRight size={22} /></button>
          </form>
          {reply && <p className="note" role="status">{reply.text}</p>}
        </section>
        <section className="tile sum-tile" aria-busy={fetching}>
          <h2>What this could get you</h2>
          <div role="status">
            {memo?.picks.length ? <><p className="huge" key={memo.mid_text}>{memo.mid_text}</p><p>views from {memo.picks.length} creator{memo.picks.length > 1 ? 's' : ''}. Likely between {memo.low_text} and {memo.high_text}, for {memo.spent_text}.</p></>
              : <p>{ask || (memo ? 'No creator I can stand behind fits these choices. Try a bigger budget or any size.' : 'Working it out…')}</p>}
          </div>
          <button className="main" disabled={!ready} onClick={go('plan')}>{busy ? 'Writing your plan…' : 'Write my plan'}</button>
        </section>
      </div>

      <div className="lane">
        <Tile ready={ready} title="See how it really turned out" text="Skip to September 2019 and see the real views these creators got." on={go('real')} />
        <Tile ready={ready} title="Compare five plans" text="Safe, many small voices, a few big names, or the most likes." on={go('options')} />
        <Tile ready={ready} title="Browse creators" big={info && info.creators.toLocaleString('en-IN')} text="Filter by topic, size, price or trust." on={go('creators')} />
        <Tile ready={ready} title="Check my guesses" big={info && `${info.coverage}%`} text={info ? `of ${info.tested.toLocaleString('en-IN')} real posts landed in my range. The goal is 80%.${info.provisional ? ' Early numbers.' : ''}` : ''} on={go('proof')} />
      </div>

      <div className="lane">
        <Tile ready={ready} title={saved.length ? 'Your saved plans' : 'Launches to try'}>
          <ul>{saved.length ? saved.slice(0, 4).map((p, i) => <li key={i}><button className="link" disabled={busy} onClick={() => load(p.brief)}>{p.name}</button> <button className="link" aria-label={`Delete ${p.name}`} onClick={() => drop(i)}>Delete</button></li>)
            : [['coffee', 'young professionals', 5e5], ['sneakers', 'college students', 25e5], ['toys', 'new parents', 3e5]].map(([product, audience, budget]) => <li key={product}><button className="link" onClick={() => { setS({ ...s, product, audience, budget }); scrollTo({ top: 0, behavior: 'smooth' }) }}>{product[0].toUpperCase() + product.slice(1)} for {audience}, {rupees(budget)}</button></li>)}</ul>
        </Tile>
        <Tile ready={ready} title="Start from a topic">
          <div className="chipset">{[...topics].sort((a, b) => b.creators - a.creators).slice(0, 8).map((t) => <button key={t.key} aria-pressed={s.product === t.name} onClick={() => { set('product', t.name); scrollTo({ top: 0, behavior: 'smooth' }) }}>{t.name}</button>)}</div>
        </Tile>
        <Tile ready={ready} title="Look up a creator">
          <form className="own" onSubmit={find}><label htmlFor="code" className="sr">Creator code</label><input id="code" value={code} maxLength="8" autoComplete="off" placeholder="A code, such as K-23" onChange={(e) => setCode(e.target.value)} /><button className="icon" aria-label="Look up" disabled={!code.trim() || !memo}><Search size={20} /></button></form>
          <p role="status">{miss || 'See their numbers, price and what to ask them.'}</p>
        </Tile>
      </div>
      <p className="fine">A working prototype on real public YouTube numbers from 2018 and 2019. Creators appear as codes, and prices are simulated.</p>
    </main>
  )
}

function Tile({ ready, title, text, big, on, children }) {
  return on
    ? <button className="tile" disabled={!ready} onClick={on}><strong>{title}</strong>{big && <b>{big}</b>}<span>{text}</span><ArrowRight className="arrow" aria-hidden /></button>
    : <section className="tile"><h2>{title}</h2>{children}</section>
}

/* The band opens under the sentence whose word was tapped. */
function Band({ k, s, set }) {
  const ref = useRef(null), [free, setFree] = useState('')
  useEffect(() => { ref.current.querySelector('[aria-pressed=true], input')?.focus({ preventScroll: true }) }, [])
  const esc = (e) => { if (e.key === 'Escape') set(k, s[k]) }
  if (k === 'budget') return <div className="choices" id="band" ref={ref} onKeyDown={esc}><Slide label="Budget" value={s.budget} min={0} max={STEPS.length - 1} step={1} from={near} to={(i) => STEPS[i]} show={rupees} wait={0} onRest={(v) => set('budget', v, false)} /><button onClick={() => set(k, s[k])}>Done</button></div>
  const p = PICK[k], list = p.list.map((x) => typeof x === 'string' ? [x, x] : x)
  return (
    <div className="choices" id="band" ref={ref} onKeyDown={esc}>
      {list.map(([v, t]) => <button key={v} aria-pressed={s[k] === v} onClick={() => set(k, v)}>{t}</button>)}
      {p.free && <form onSubmit={(e) => { e.preventDefault(); if (free.trim()) set(k, free.trim()) }}><label className="sr" htmlFor="free">{p.free}</label><input id="free" value={free} maxLength="50" placeholder={p.free} onChange={(e) => setFree(e.target.value)} /><button disabled={!free.trim()}>Use</button></form>}
    </div>
  )
}
