import React from 'react'
import { keep, logScale, Range } from './parts.jsx'

export default function Plan({ memo, diff, stage, real, say, busy, openCreator }) {
  const b = memo.brief, done = stage === 'revealed', draft = stage === 'draft'
  const at = memo.picks.length ? logScale([...memo.picks.flatMap((p) => [p.low, p.high]), ...(done ? real.rows.flatMap((r) => r.posts.map((p) => p.views)) : [])]) : null
  const rules = [b.cautious && 'low estimates throughout', b.max_subs && `creators up to ${b.max_subs.toLocaleString('en-IN')} subscribers`, b.min_subs && `creators above ${b.min_subs.toLocaleString('en-IN')} subscribers`,
    b.max_posts < 3 && `at most ${b.max_posts} post${b.max_posts > 1 ? 's' : ''} each`].filter(Boolean)
  return (
    <main className="memo" aria-busy={busy}>
      <p className="for">
        {done ? '30 September 2019' : '1 July 2019'}. For {b.product || 'your launch'}{b.audience && `, aimed at ${b.audience}`}. Budget {b.budget_text}. I looked at creators who post about {b.topic_names.join(', ')}, and planned for {b.goal === 'reach' ? 'the most views' : 'the most likes'}{rules.length > 0 && `, with ${rules.join(' and ')}`}.
      </p>
      {done ? <><h1>Here is what really happened.</h1><p className="sum">{real.text}</p></> : <><h1>{memo.headline}</h1><p className="sum">{memo.summary}</p></>}
      {diff && draft && <p className="cost"><strong>What changed.</strong> {keep(diff.cost)}{diff.gone.length > 0 && keep(` Out: ${diff.gone.join(', ')}.`)}</p>}
      {memo.problems.map((p) => <p key={p} className="cost">{keep(p)}</p>)}
      {memo.picks.length > 0 && !done && (
        <dl className="facts">
          <div><dt>Likes to expect</dt><dd>{memo.likes_text}</dd></div>
          <div><dt>Cost per 1,000 views</dt><dd>{memo.per_1000_text}</dd></div>
          <div><dt>Posts</dt><dd>{memo.picks.reduce((n, p) => n + p.posts, 0)}</dd></div>
        </dl>
      )}

      <ol className="picks">
        {memo.picks.map((p) => {
          const change = draft && diff?.lines[p.code], r = done && real.rows.find((x) => x.code === p.code)
          return (
            <li key={p.code} data-row={p.code} className={`pick ${change ? 'changed' : ''}`}>
              <div className="who">
                <h3><button className="code" onClick={() => openCreator(p.code)}>{p.code}</button></h3>
                <p>{p.topic}</p><p>{p.subs_text} subscribers</p>
              </div>
              <div className="why">
                <p className="deal">
                  <strong>{p.posts} post{p.posts > 1 ? 's' : ''}, {p.cost_text}{p.quoted ? '' : '*'}</strong>
                  <span>week {p.weeks.join(', ')}</span>
                  {p.quoted && <span>your quote</span>}
                  {p.trust === 'check' && <span className="flag">Worth checking</span>}
                  {change && <span className="mark">{change}</span>}
                </p>
                <p>{keep(p.reason)}</p>
                <div className="range">
                  <Range {...p} at={at} dots={r ? r.posts : []} label={`Per post: likely ${p.low_text} to ${p.high_text} views, middle ${p.mid_text}`} />
                  <p className="nums"><span>{p.low_text}</span><strong>{p.mid_text}</strong><span>{p.high_text} views a post</span></p>
                  {r && <p className="real">{r.posts.length ? 'Really got ' + r.posts.map((x) => x.text + (x.inside ? '' : ` (${x.side} my range)`)).join(', ') + '.' : `No ${p.topic} post in this period.${r.other ? ` Their next posts on other topics got ${r.other}. I do not count those.` : ''}`}</p>}
                </div>
                {draft && <p className="acts"><button className="link" onClick={() => openCreator(p.code)}>Details and price</button><button className="link" disabled={busy} onClick={() => say(`Remove ${p.code}`)}>Leave out</button></p>}
              </div>
            </li>
          )
        })}
      </ol>
      {memo.note && <p>{memo.note}</p>}

      {memo.question && draft && (
        <section className="question">
          <h2>One question that would change this plan</h2>
          <p>{memo.question.text}</p>
          <div>{memo.question.options.map((o) => <button key={o.text} disabled={busy} onClick={() => say(o.text)}>{o.label}</button>)}</div>
        </section>
      )}

      <div className="two">
        {memo.gave_up.length > 0 && <section>
          <h2>What I gave up</h2>
          {memo.gave_up.map((g) => <p key={g.code}><button className="code" onClick={() => openCreator(g.code)}>{g.code}</button> {keep(g.text)}</p>)}
        </section>}
        <section><h2>What could prove me wrong</h2>{memo.doubts.map((d) => <p key={d}>{keep(d)}</p>)}</section>
      </div>
      <footer><p>* Simulated price, based on subscriber count. Views are estimates from a model trained on real posts. The bars share one scale and show where 8 in 10 posts should land.</p></footer>
    </main>
  )
}
