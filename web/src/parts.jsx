import React, { useEffect, useRef, useState } from 'react'
import { Drawer } from 'vaul'
import { X } from 'lucide-react'

/* Keep creator codes such as K-23 on one line. */
export const keep = (t) => t.replace(/\b([A-Z])-(\d)/g, '$1\u2060-\u2060$2')

export async function post(path, body) {
  const r = await fetch('/api/' + path, body ? { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify(body) } : undefined)
  if (!r.ok) throw new Error(r.status)
  return r.json()
}

/* Answers never change for the same question, so each is asked once. */
const known = new Map()
export function fetchOnce(path, body) {
  const k = path + JSON.stringify(body)
  if (known.has(k)) return Promise.resolve(known.get(k))
  return post(path, body).then((d) => { if (known.size > 80) known.clear(); known.set(k, d); return d })
}

/* The last answer stays on screen while the next one loads. */
export function useLoad(path, body) {
  const key = path + JSON.stringify(body), [data, set] = useState(() => known.get(key) || null), [bad, setBad] = useState(false)
  useEffect(() => {
    if (known.has(key)) { set(known.get(key)); return }
    let ok = true
    setBad(false)
    const t = setTimeout(() => fetchOnce(path, body).then((d) => ok && set(d), () => ok && setBad(true)), 80)
    return () => { ok = false; clearTimeout(t) }
  }, [key])
  return [data, bad]
}

export const logScale = (values) => {
  const v = values.filter((x) => x > 0), lo = Math.log(Math.min(...v) * 0.8), hi = Math.log(Math.max(...v) * 1.2)
  return (x) => `${Math.min(100, Math.max(0, (100 * (Math.log(Math.max(1, x)) - lo)) / (hi - lo)))}%`
}

/* Low to high as a band, middle as a tick, real results as dots. */
export function Range({ low, mid, high, at, label, dots = [] }) {
  const left = at(low)
  return (
    <div className="track" role="img" aria-label={label}>
      <span className="band" style={{ left, width: `calc(${at(high)} - ${left})` }} />
      <span className="mid" style={{ left: at(mid) }} />
      {dots.map((p, i) => <span key={i} className={`dot ${p.inside ? '' : 'miss'}`} style={{ left: at(p.views), animationDelay: `${1300 + i * 160}ms` }} />)}
    </div>
  )
}

export function Seg({ label, value, options, onChange }) {
  return (
    <fieldset className="seg">
      <legend>{label}</legend>
      <div>{options.map(([v, t]) => <button type="button" key={String(v)} aria-pressed={v === value} onClick={() => v !== value && onChange(v)}>{t}</button>)}</div>
    </fieldset>
  )
}

export function Sheet({ open, onClose, title, text, children }) {
  const [wide, setWide] = useState(() => innerWidth > 720)
  useEffect(() => { const f = () => setWide(innerWidth > 720); addEventListener('resize', f); return () => removeEventListener('resize', f) }, [])
  return (
    <Drawer.Root open={open} onOpenChange={(o) => !o && onClose()} direction={wide ? 'right' : 'bottom'} handleOnly={!wide}>
      <Drawer.Portal>
        <Drawer.Overlay className="veil" />
        <Drawer.Content className={`sheet ${wide ? 'side' : 'foot'}`}>
          {!wide && <Drawer.Handle className="handle" />}
          <div className="sheet-in">
            <div className="sheet-top"><Drawer.Title>{title}</Drawer.Title><button className="icon" aria-label="Close" onClick={onClose}><X size={20} /></button></div>
            <Drawer.Description>{text}</Drawer.Description>
            {children}
          </div>
        </Drawer.Content>
      </Drawer.Portal>
    </Drawer.Root>
  )
}

/* A slider that shows its value at once and only asks for a new plan when it rests. */
export function Slide({ label, value, min, max, step, show, onRest, wait = 300, to = (x) => x, from = (x) => x }) {
  const [v, set] = useState(value), t = useRef()
  useEffect(() => set(value), [value])
  const id = label.replace(/\W/g, '')
  return (
    <div className="slide">
      <label htmlFor={id}>{label}</label><output htmlFor={id}>{show(v)}</output>
      <input id={id} type="range" min={min} max={max} step={step} value={from(v)} aria-valuetext={show(v)}
        onChange={(e) => { const n = to(+e.target.value); set(n); clearTimeout(t.current); if (wait) t.current = setTimeout(() => onRest(n), wait); else onRest(n) }} />
    </div>
  )
}

export const rupees = (n) => n >= 1e7 ? `₹${+(n / 1e7).toFixed(2)} crore` : n >= 1e5 ? `₹${+(n / 1e5).toFixed(2)} lakh` : `₹${n.toLocaleString('en-IN')}`
export const TRUST = { clear: 'Clear', check: 'Worth checking', hold: 'On hold' }
