/* Page moves, ported from the Habit OS book of 100 transitions (numbers kept) to any screen size.
   Each one is used for one meaning only, so it helps people know where they went. */
import { flushSync } from 'react-dom'

const INK = 'var(--ink)', SAGE = 'var(--sage)', TEAL = 'var(--line)', GREEN = 'var(--deep)'
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches

const MOVES = {
  // 79 the receipt: a new plan is printed, line by line
  print: [900, ({ B, a }) => {
    a(B, { clipPath: ['inset(0 0 100% 0)', 'inset(0 0 0% 0)'] }, { to: .26, ease: 'cubic-bezier(.6,0,.2,1)' })
    a(B.querySelector('.memo') || B.firstChild, { transform: ['translateY(-100vh)', 'translateY(0)'] }, { from: .2, to: .97, ease: 'steps(9,end)' })
  }],
  // 25 two lifts: comparing plans side by side
  lifts: [850, ({ A, B, a, cut, H }) => {
    const x = cut(A, 2), y = cut(B, 2), e = 'cubic-bezier(.5,0,.1,1)'
    const K = [[[0, 0], [.24, .35], [.5, .35], [.74, 1], [1, 1]], [[0, 0], [.24, 0], [.5, .7], [.74, .7], [1, 1]]]
    ;[0, 1].forEach((i) => {
      a(x[i].el, K[i].map(([offset, v]) => ({ offset, transform: `translateY(${-v * H}px)`, easing: e })), { ease: 'linear' })
      a(y[i].el, K[i].map(([offset, v]) => ({ offset, transform: `translateY(${H - v * H}px)`, easing: e })), { ease: 'linear' })
    })
  }],
  // 23 rows running in: the list of creators
  rows: [750, ({ B, a, mk, cut, W }) => {
    const end = [.8, .62, .92, .7, .98, .76]
    cut(B, 1, 6).forEach((p, i) => {
      a(p.el, { transform: [`translateX(${W + 1}px)`, 'none'] }, { from: .02 + (i % 3) * .03, to: end[i], ease: 'cubic-bezier(.45,.05,.25,1)' })
      a(mk(`left:0;top:0;width:100%;height:3px;background:${INK}`, p.el), { opacity: [1, 0] }, { from: .85 })
    })
  }],
  // 34 tear-off pages: the calendar
  leaves: [800, ({ B, a, mk, cut }) => cut(B, 1, 8).forEach((p) => {
    const r = 7 - p.j, f = mk(`inset:0;background:${p.j % 2 ? TEAL : SAGE};border-bottom:3px solid ${INK};transform-origin:50% 0`, p.el)
    a(p.el, { transform: [`translateY(${-p.y - p.h * 1.5}px)`, 'none'] }, { from: r * .04, to: .28 + r * .04, ease: 'cubic-bezier(.4,0,.5,1)' })
    a(f, { transform: ['scaleY(1)', 'scaleY(0)'] }, { from: .6 + p.j * .015, to: .85 + p.j * .015 })
  })],
  // 46 the ruler: measuring how good the guesses were
  ruler: [850, ({ B, a, mk, cut, W, H }) => {
    cut(B, 5).forEach((p, i) => a(p.el, { clipPath: ['inset(100% 0 0 0)', 'inset(0% 0 0 0)'] }, { from: .2 + i * .09, to: .62 + i * .09 }))
    const u = W / 50, foot = document.querySelector('.bar')?.offsetHeight || 0, r = mk(`left:0;top:${H - foot - 72}px;width:${W}px;height:72px;background:${TEAL}`)
    mk(`inset:0 0 auto;height:15px;background:repeating-linear-gradient(90deg,${INK} 0 2px,transparent 2px ${u}px)`, r)
    mk(`inset:0 0 auto;height:32px;background:repeating-linear-gradient(90deg,${INK} 0 3px,transparent 3px ${u * 10}px)`, r)
    a(r, [{ transform: `translate(${-W}px,0)`, easing: 'cubic-bezier(.3,.7,.2,1)' }, { transform: 'none', offset: .35 }, { transform: 'none', offset: .78, easing: 'ease-in' }, { transform: `translate(0,${foot + 72}px)` }], { ease: 'linear' })
  }],
  // 8 three drawers: back to the plan
  drawers: [680, ({ B, a, mk, W, H }) => {
    [[0, .17], [.17, .48], [.65, .35]].forEach(([y, h], i) => {
      const o = mk(`left:0;top:${y * H}px;width:${W}px;height:${h * H + 1}px;overflow:hidden`), c = B.cloneNode(true)
      c.style.cssText = `position:absolute;left:0;top:${-y * H}px;width:${W}px;height:${H}px`
      o.append(c)
      const t = { from: i * .16, to: .66 + i * .16 }
      a(o, { transform: [`translateX(${W + 1}px)`, 'none'] }, { ...t, ease: 'cubic-bezier(.5,0,.15,1)' })
      a(mk(`left:12px;top:calc(50% - 20px);width:6px;height:40px;border-radius:3px;background:${INK}`, o), { transform: ['scaleY(1)', 'scaleY(0)'] }, { from: t.to - .12, to: t.to })
    })
    B.style.visibility = 'hidden'
  }],
  // 4 the clock hand: three months pass
  clock: [1500, ({ B, a, mk, W, H }) => {
    const x = W / 2, y = H / 2, e = 'cubic-bezier(.45,0,.3,1)'
    B.style.maskImage = `conic-gradient(from 0deg at ${x}px ${y}px,#000 var(--hand),transparent var(--hand))`
    a(B, { '--hand': ['0deg', '360deg'] }, { from: .12, to: .92, ease: e })
    a(B, { visibility: ['hidden', 'visible'] }, { from: .12, to: .13, ease: 'step-end' })
    const r = mk(`left:${x}px;top:${y}px;width:0;height:0`), h = mk(`left:-3px;bottom:0;width:6px;height:${Math.hypot(x, y)}px;background:${GREEN};transform-origin:50% 100%`, r)
    a(r, { transform: ['rotate(0deg)', 'rotate(360deg)'] }, { from: .12, to: .92, ease: e })
    a(h, [{ transform: 'scaleY(0)' }, { transform: 'scaleY(1)', offset: .14 }, { transform: 'scaleY(1)', offset: .88 }, { transform: 'scaleY(0)' }], { ease: 'linear' })
  }],
  // 5 cut in half: this plan is put away
  halves: [700, ({ A, a, mk, W, H }) => {
    const Y = H * .5
    ;[[0, -1], [Y, 1]].forEach(([y, d]) => {
      const o = mk(`left:0;top:${y}px;width:${W}px;height:${Y}px`), w = mk('inset:0;overflow:hidden', o), c = A.cloneNode(true)
      c.style.cssText = `position:absolute;left:0;top:${-y}px;width:${W}px;height:${H}px`
      w.append(c)
      a(mk(`left:0;width:100%;height:3px;background:${GREEN};transform-origin:0 50%;${d < 0 ? 'bottom:0' : 'top:0'}`, o), { transform: ['scaleX(0)', 'scaleX(1)'] }, { to: .38 })
      a(o, { transform: ['none', `translateY(${d * (Y + 4)}px)`] }, { from: .36, ease: 'cubic-bezier(.7,0,.2,1)' })
    })
    A.style.visibility = 'hidden'
  }],
  // 86 water level: a flat line rises, and the light or dark page rises behind it
  water: [900, ({ A, B, a, mk, H }) => {
    const w = mk('inset:0;overflow:hidden'), c = A.cloneNode(true), up = { clipPath: ['inset(100% 0 0 0)', 'inset(0% 0 0 0)'] }
    c.style.transform = 'translateX(18px)'
    w.append(c)
    mk('inset:0;background:rgb(128 128 128 / .22)', w)
    a(w, up, { to: .72, ease: 'cubic-bezier(.4,0,.4,1)' })
    w.after(B)
    a(B, up, { from: .22, ease: 'cubic-bezier(.4,0,.2,1)' })
    a(mk(`left:0;top:-2px;width:100%;height:2px;background:${GREEN}`), { transform: [`translateY(${H + 2}px)`, 'none'] }, { to: .72, ease: 'cubic-bezier(.4,0,.4,1)' })
  }],
}

let live = null
function snap() {
  const el = document.querySelector('.screen'), r = el.getBoundingClientRect(), d = document.createElement('div'), c = el.cloneNode(true)
  d.className = 'layer'
  c.style.cssText = `position:absolute;left:${r.left}px;top:${r.top}px;width:${r.width}px;margin:0`
  c.querySelectorAll('[id]').forEach((n) => n.removeAttribute('id'))
  d.append(c)
  return d
}

/* Change the page inside `update`, showing the move between before and after. */
export function travel(name, update, stay = false) {
  const done = () => { live?.remove(); live = null }
  done()
  if (!name || calm() || document.hidden) { flushSync(update); if (!stay) window.scrollTo(0, 0); return Promise.resolve() }
  const [ms, move] = MOVES[name], A = snap()
  A.style.background = getComputedStyle(document.documentElement).backgroundColor
  A.dataset.theme = document.documentElement.dataset.theme     // the old page keeps its old colours
  flushSync(update)
  if (!stay) window.scrollTo(0, 0)
  const B = snap(), S = document.createElement('div'), W = innerWidth, H = innerHeight, runs = []
  B.style.background = getComputedStyle(document.documentElement).backgroundColor
  S.className = 'stage'
  S.setAttribute('aria-hidden', 'true')
  S.inert = true
  S.append(A, B)
  document.body.append(S)
  live = S
  const mk = (css, parent = S) => { const d = document.createElement('div'); d.style.cssText = 'position:absolute;' + css; parent.append(d); return d }
  const a = (el, frames, { from = 0, to = 1, ease = 'cubic-bezier(.6,0,.1,1)' } = {}) =>
    runs.push(el.animate(frames, { delay: from * ms, duration: Math.max(1, (to - from) * ms), fill: 'both', easing: ease }).finished)
  const cut = (L, cols, rows = 1) => {
    const o = []
    for (let j = 0; j < rows; j++) for (let i = 0; i < cols; i++) {
      const x = Math.round(i * W / cols), y = Math.round(j * H / rows), w = Math.round((i + 1) * W / cols) - x, h = Math.round((j + 1) * H / rows) - y
      const el = mk(`left:${x}px;top:${y}px;width:${w}px;height:${h}px;overflow:hidden`), c = L.cloneNode(true)
      c.style.cssText = `position:absolute;left:${-x}px;top:${-y}px;width:${W}px;height:${H}px;background:${L.style.background}`
      el.append(c)
      o.push({ el, i, j, x, y, w, h })
    }
    L.style.visibility = 'hidden'
    return o
  }
  try { move({ A, B, W, H, a, mk, cut }) } catch { done(); return Promise.resolve() }
  return Promise.all(runs).catch(() => {}).then(() => { if (live === S) done() })
}

/* Rows that stay after a pushback glide to their new place. */
export const places = () => new Map([...document.querySelectorAll('.screen [data-row]')].map((e) => [e.dataset.row, e.getBoundingClientRect().top + scrollY]))
export function glide(before) {
  if (calm()) return
  document.querySelectorAll('.screen [data-row]').forEach((e) => {
    const old = before.get(e.dataset.row), now = e.getBoundingClientRect().top + scrollY, o = { duration: 520, easing: 'cubic-bezier(.5,0,.1,1)' }
    if (old == null) e.animate({ clipPath: ['inset(0 100% 0 0)', 'inset(0 0 0 0)'] }, o)
    else if (Math.abs(old - now) > 2) e.animate({ transform: [`translateY(${old - now}px)`, 'none'] }, o)
  })
}
