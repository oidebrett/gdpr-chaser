// GDPR Chaser: a read-only Hermes Desktop page. The data comes from dashboard/plugin_api.py, which reads ~/.gdpr-chaser.
// Hermes loads this file as it is: no JSX, and imports only from the plugin SDK and React.
import { Button, host, useQuery, ROUTES_AREA, SIDEBAR_NAV_AREA, PALETTE_AREA } from '@hermes/plugin-sdk'
import { createElement, useEffect, useLayoutEffect, useRef, useState } from 'react'

const ID = 'gdpr-chaser'
const ROUTE = '/gdpr-chaser'
let CTX = null

const el = (tag, props, ...kids) => createElement(tag, props || null, ...kids.map(k => k === false ? null : k))
const plural = (n, one, many) => n.toLocaleString() + ' ' + (n === 1 ? one : many || one + 's')
const soft = { color: 'var(--ui-text-tertiary)', fontSize: 13 }
const num = { textAlign: 'right', fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }
const STATUS = { late: ['Late', 'var(--ui-red)'], you: ['Needs you', 'var(--ui-orange)'], waiting: ['Waiting', undefined], closed: ['Closed', 'var(--ui-text-tertiary)'] }
// Chart fills, checked for colour-blind readers in light and dark. The theme's own orange and red are for text.
const FILL = { late: '#c8372d', intime: 'var(--ui-text-tertiary)' }
const THEME = { '--gc-line': 'var(--ui-stroke-secondary)', '--gc-soft': 'var(--ui-text-tertiary)', '--gc-green': '#2f8a52', '--gc-ground': 'color-mix(in srgb, currentColor 6%, transparent)', '--gc-paper': 'color-mix(in srgb, currentColor 3%, transparent)' }
const CSS = `
/* route */
.gc-route{container-type:inline-size;margin-top:36px}
.gc-route h2{font-size:22px;font-weight:650;line-height:1.25;letter-spacing:-.01em;margin:0 0 4px;text-wrap:balance}
.gc-track{position:relative;display:grid;grid-template-columns:var(--cols);margin-top:20px}
.gc-stop{position:relative;min-width:0;padding:22px 12px 0 0}
.gc-stop::before{content:'';position:absolute;top:5px;left:12px;right:0;height:2px;background:var(--gc-line)}
.gc-stop:nth-last-child(2)::before{display:none}
.gc-stop::after{content:'';position:absolute;top:0;left:0;width:12px;height:12px;border-radius:50%;box-sizing:border-box;border:2px solid var(--gc-line);background:var(--gc-ground)}
.gc-has::after{border-color:var(--gc-green);background:var(--gc-green)}
.gc-on .gc-live::before{background:repeating-linear-gradient(90deg,var(--gc-green) 0 6px,var(--gc-line) 6px 16px);background-size:16px 2px;animation:gc-flow 1.2s linear infinite}
.gc-stop h3{font-size:12px;font-weight:500;line-height:1.3;min-height:2.6em;margin:0;color:var(--gc-soft)}
.gc-stop b{display:block;font-size:22px;font-weight:650;line-height:1.3;font-variant-numeric:tabular-nums;color:var(--gc-soft)}
.gc-has b,.gc-has h3{color:inherit}
.gc-stop ul{display:grid;grid-template-columns:repeat(auto-fill,minmax(92px,1fr));gap:8px;list-style:none;margin:8px 0 0;padding:0}
.gc-letter{position:relative;overflow:hidden;min-width:0;padding:19px 6px 12px 8px;border:1px solid var(--gc-line);border-radius:4px;background:var(--gc-paper);font-size:13px;line-height:1.35}
.gc-letter::before{content:'';position:absolute;inset:0 0 auto;height:14px;background:linear-gradient(to top right,transparent calc(50% - .6px),var(--gc-line) 50%,transparent calc(50% + .6px)) left/50% 100% no-repeat,linear-gradient(to top left,transparent calc(50% - .6px),var(--gc-line) 50%,transparent calc(50% + .6px)) right/50% 100% no-repeat}
.gc-letter strong{display:block;font-weight:600;white-space:nowrap;overflow:hidden;text-overflow:ellipsis}
.gc-letter small{display:block;font-size:12px;color:var(--gc-soft)}
.gc-letter i{position:absolute;left:0;bottom:0;height:4px;min-width:4px;background:var(--fill)}
.gc-more{align-self:center;font-size:12px;color:var(--gc-soft)}
.gc-lens{position:absolute;top:0;left:0;box-sizing:border-box;border:2px solid var(--gc-green);border-radius:7px;overflow:hidden;pointer-events:none;opacity:0;transition:transform .8s cubic-bezier(.6,0,.2,1),width .8s,height .8s,opacity .3s}
.gc-lens::after{content:'';position:absolute;inset:0;background:linear-gradient(90deg,transparent,color-mix(in srgb,var(--gc-green) 26%,transparent),transparent);transform:translateX(-100%)}
.gc-on .gc-lens::after{animation:gc-read 2.8s ease-in-out infinite}
.gc-foot{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:44px;margin-top:14px;font-size:14px}
.gc-foot button{font:inherit;font-size:13px;color:var(--gc-soft);background:none;border:0;padding:4px 0;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.gc-watch{display:inline-flex;align-items:center;gap:8px;font-size:13px;color:var(--gc-soft)}
.gc-watch::before{content:'';width:8px;height:8px;border-radius:50%;background:var(--gc-soft)}
.gc-watch.gc-on::before{background:var(--gc-green);animation:gc-pulse 2s ease-out infinite}
.gc-watch.gc-stale::before{background:#d08a00}
@keyframes gc-flow{to{background-position:16px 0}}
@keyframes gc-read{30%{transform:translateX(-100%)}80%,to{transform:translateX(100%)}}
@keyframes gc-pulse{0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--gc-green) 55%,transparent)}70%,to{box-shadow:0 0 0 8px transparent}}
@container (max-width:840px){
.gc-track{grid-template-columns:1fr}
.gc-stop{display:grid;grid-template-columns:1fr auto;align-items:baseline;padding:0 0 14px 26px}
.gc-stop ul{grid-column:1/-1}
.gc-stop b{font-size:15px;order:1}
.gc-stop h3{min-height:0}
.gc-stop ul{order:2}
.gc-stop::before{top:16px;bottom:-4px;left:5px;right:auto;width:2px;height:auto}
.gc-on .gc-live::before{background:var(--gc-green);animation:none}
.gc-stop::after{top:4px}
}
@media (prefers-reduced-motion:reduce){.gc-route *,.gc-route *::before,.gc-route *::after,.gc-watch::before{animation:none!important;transition:none!important}}
/* end route */
.gc-hero{display:flex;flex-wrap:wrap;align-items:flex-end;gap:12px 40px}.gc-hero>p{flex:1 1 280px;max-width:46ch;margin:0 0 8px;font-size:14px;line-height:1.5}
`

// The route: every letter at the stage it has reached. Its bar fills as the company's time to answer runs out.
const SHOWN = 12     // letters drawn per stage
const STALE = 8      // days without a run before the page stops saying that anyone is on watch: the check is weekly
const FILLS = { waiting: '#2f8a52', you: '#d08a00', late: '#c8372d', closed: 'var(--gc-soft)' }
const DAY = 86400000
function ago(from) {
  const m = Math.max(0, Math.round((Date.now() - new Date(from)) / 60000))
  return m < 2 ? 'just now' : m < 60 ? m + ' minutes ago' : m < 1440 ? plural(Math.round(m / 60), 'hour') + ' ago' : plural(Math.round(m / 1440), 'day') + ' ago'
}
function watch(d) {
  const open = d.requests.filter(r => r.status !== 'closed')
  const stale = d.last_run && Date.now() - new Date(d.last_run) > STALE * DAY
  const ran = d.last_run ? ', last run ' + ago(d.last_run) : ''
  return !open.length ? { on: false, cls: '', text: 'Nothing to watch' }
    : stale ? { on: false, cls: 'gc-stale', text: 'Not on watch' + ran } : { on: true, cls: 'gc-on', text: 'Agent on watch' + ran }
}
function headline(d) {
  const you = d.counts.needs_you, late = d.counts.late, wait = d.requests.filter(r => r.status === 'waiting').length
  return [you ? plural(you, 'request needs', 'requests need') + ' you.' : 'Nothing needs you.', late ? plural(late, 'company is', 'companies are') + ' late.' : '',
    wait ? plural(wait, 'company is', 'companies are') + ' on the clock.' : ''].filter(Boolean).join(' ')
}
function short(r) {
  if (r.stage === 'closed') return 'closed'
  if (r.stage === 'complaint') return 'with the authority'
  if (r.stage === 'answered') return 'check the answer'
  if (r.days_left == null) return 'ready to send'
  return r.days_left < 0 ? plural(-r.days_left, 'day') + ' late' : plural(r.days_left, 'day') + ' left'
}
function used(r) {
  if (r.stage === 'closed' || r.days_left == null) return 0
  return Math.min(1, Math.max(0, 1 - r.days_left * DAY / Math.max(DAY, new Date(r.due) - new Date(r.sent))))
}
const brief = r => r.company.split(' (')[0]
const lettersAt = (d, s) => d.requests.filter(r => r.stage === s.id && r.state !== 'dropped')
const columns = d => d.stages.map(s => s.total ? 'minmax(104px,' + Math.min(4, 1 + s.total) + 'fr)' : 'minmax(76px,1fr)').join(' ')
const watched = d => d.stages.flatMap(s => lettersAt(d, s).slice(0, SHOWN)).filter(r => r.status !== 'closed')
const caption = r => ': ' + r.next + (r.days_left == null || r.stage === 'complaint' ? '' : ', ' + short(r)) + '.'
function place(track, ref) {
  if (!track || !track.isConnected) return
  const lens = track.querySelector('.gc-lens'), at = ref && track.querySelector('[data-ref="' + ref + '"]')
  if (!at) { lens.style.opacity = 0; return }
  const first = lens.style.opacity !== '1'  // appear in place, then glide
  if (first) lens.style.transition = 'none'
  const a = at.getBoundingClientRect(), t = track.getBoundingClientRect()
  lens.style.width = a.width + 8 + 'px'
  lens.style.height = a.height + 8 + 'px'
  lens.style.transform = 'translate(' + (a.left - t.left - 4) + 'px,' + (a.top - t.top - 4) + 'px)'
  lens.style.opacity = 1
  if (first) { lens.getBoundingClientRect(); lens.style.transition = '' }
}
const calm = () => matchMedia('(prefers-reduced-motion: reduce)').matches
// end of the route's logic

function deadline(r) {
  if (r.days_left == null) return r.due || '–'
  return r.due + (r.days_left < 0 ? ', ' + plural(-r.days_left, 'day') + ' over' : ', ' + plural(r.days_left, 'day') + ' left')
}

function Table({ head, rows }) {
  const cell = { padding: '8px 16px 8px 0', borderBottom: '1px solid var(--ui-stroke-tertiary)', textAlign: 'left', verticalAlign: 'top' }
  return el('div', { style: { overflowX: 'auto' } }, el('table', { style: { width: '100%', borderCollapse: 'collapse', fontSize: 13 } },
    head ? el('thead', null, el('tr', null, head.map((h, i) => el('th', { key: h, scope: 'col', style: { ...cell, ...soft, fontWeight: 500, ...(h === 'Work' ? num : {}) } }, h)))) : null,
    el('tbody', null, rows.map((row, i) => el('tr', { key: i }, row.map(([content, style], j) => el('td', { key: j, style: { ...cell, ...style } }, content)))))))
}

function Section({ title, children }) {
  return el('section', { style: { marginTop: 32 } }, el('h2', { style: { fontSize: 15, fontWeight: 650, marginBottom: 6 } }, title), children)
}

function Jobs({ j }) {
  const bit = (share, opacity) => el('div', { style: { width: share * 100 + '%', minWidth: share > 0 ? 3 : 0, background: 'var(--ui-green)', opacity } })
  return el('section', { style: { marginTop: 20 } },
    el('div', { className: 'gc-hero' },
      el('div', { style: { color: 'var(--ui-green)' } },
        el('div', { style: { fontSize: 'clamp(72px, 14vw, 152px)', lineHeight: 0.95, letterSpacing: '-0.04em', fontWeight: 750, fontVariantNumeric: 'tabular-nums' } }, j.display),
        el('div', { style: { fontSize: 20, fontWeight: 650, marginTop: 6 } }, 'estimated full-time human ' + (j.display === '1.0' ? 'job' : 'jobs'))),
      el('p', null, (j.hours
        ? 'Answering you took companies about ' + plural(j.hours, 'hour') + ' of human work in the last 12 months.' + (j.hours_coming ? ' They still owe you about ' + plural(j.hours_coming, 'hour') + '.' : '')
        : 'Companies have not had to do any work for you yet. This starts when you send your first request.')
        + (j.people_for_one ? ' ' + plural(j.people_for_one, 'person', 'people') + ' with requests like yours would keep one full-time job filled.' : ''))),
    el('div', { role: 'img', 'aria-label': (j.share_of_next * 100).toFixed(1) + '% of the way to the next whole job',
      style: { display: 'flex', height: 12, borderRadius: 6, overflow: 'hidden', background: 'var(--ui-stroke-tertiary)', marginTop: 20 } }, bit(j.share_of_next, 1), bit(j.share_coming, 0.4)),
    el('div', { style: { ...soft, display: 'flex', justifyContent: 'space-between', gap: 16, marginTop: 6 } },
      el('span', null, 'Solid: done. Faint: still owed.'), el('span', null, 'Next whole job: ' + j.hours_per_job.toLocaleString() + ' hours')),
    el('details', { style: { ...soft, marginTop: 10 } }, el('summary', { style: { cursor: 'pointer' } }, 'How this is estimated'),
      el('p', { style: { margin: '8px 0', maxWidth: '65ch' } }, j.note),
      j.lines.length ? el('div', { style: { maxWidth: 520 } }, el(Table, { rows: j.lines.map(l => [[l.label], [l.count, num], [l.hours + ' h', num]]) })) : null,
      el('p', { style: { margin: '8px 0', maxWidth: '65ch' } }, 'One job is ' + j.hours_per_job.toLocaleString() + ' hours a year. '
        + (j.survey.answers ? 'At the ' + j.survey.hours_each + ' hours per request reported in a ' + j.survey.source + ', the answers alone would be ' + j.survey.display + ' jobs.'
          : 'For comparison, a ' + j.survey.source + ', reported ' + j.survey.hours_each + ' hours per access request.'))))
}

function Key({ items }) {
  return el('div', { style: { display: 'flex', flexWrap: 'wrap', gap: '4px 20px', fontSize: 13, margin: '4px 0 12px' } }, items.map(([part, text]) =>
    el('span', { key: part }, el('i', { style: { display: 'inline-block', width: 10, height: 10, borderRadius: 2, marginRight: 6, background: FILL[part] } }), text)))
}

// One row: a name, a bar on the shared scale, and one number at its end. The bar leaves room for the number.
function Bar({ name, small, parts, most, end, says }) {
  const total = parts.reduce((n, p) => n + p[1], 0)
  return el('li', { title: says, style: { display: 'grid', gridTemplateColumns: 'minmax(110px, 26%) 1fr', gap: 16, alignItems: 'center', fontSize: 13, padding: '6px 0' } },
    el('span', null, name, small ? el('div', { style: { ...soft, fontSize: 12 } }, small) : null),
    el('span', { role: 'img', 'aria-label': says, style: { display: 'flex', alignItems: 'center', gap: 8, minWidth: 0 } },
      total ? el('div', { style: { display: 'flex', gap: 2, height: 16, borderRadius: '0 4px 4px 0', overflow: 'hidden', width: 'calc((100% - 80px) * ' + total / most + ')' } },
        parts.filter(p => p[1]).map(p => el('i', { key: p[0], style: { flex: p[1] + ' 0 0', minWidth: 3, background: FILL[p[0]] } }))) : null,
      el('b', { style: { fontWeight: 600, fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' } }, end)))
}

function Bars({ children }) {
  return el('ul', { style: { listStyle: 'none', margin: 0, padding: 0 } }, children)
}

function Route({ d }) {
  const track = useRef(null), list = watched(d), state = watch(d)
  const [at, setAt] = useState(null), [paused, setPaused] = useState(calm), [held, setHeld] = useState(false)
  const now = list.find(r => r.ref === at) || list[0], moving = state.on && !paused
  useLayoutEffect(() => { place(track.current, state.on && now ? now.ref : null) })
  useEffect(() => {
    const seen = new ResizeObserver(() => setAt(ref => { place(track.current, state.on ? ref || (list[0] && list[0].ref) : null); return ref }))
    seen.observe(track.current)
    return () => seen.disconnect()
  }, [state.on, list.map(r => r.ref).join()])
  useEffect(() => {
    if (!moving || held || list.length < 2) return
    const timer = setTimeout(() => setAt(list[(list.indexOf(now) + 1) % list.length].ref), 2800)
    return () => clearTimeout(timer)
  })
  return el('section', { className: 'gc-route' }, el('h2', null, headline(d)),
    el('div', { ref: track, className: 'gc-track' + (moving ? ' gc-on' : ''), style: { '--cols': columns(d) } },
      d.stages.map(s => {
        const all = lettersAt(d, s)
        return el('div', { key: s.id, className: 'gc-stop' + (s.total ? ' gc-has' : '') + (s.total && s.id !== 'closed' ? ' gc-live' : '') }, el('b', null, s.total), el('h3', null, s.label),
          all.length ? el('ul', null, all.slice(0, SHOWN).map(r => el('li', { key: r.ref, className: 'gc-letter', 'data-ref': r.ref, title: r.company + caption(r), style: { '--fill': FILLS[r.status] },
            onMouseEnter: () => { if (r.status !== 'closed') { setAt(r.ref); setHeld(true) } }, onMouseLeave: () => setHeld(false) },
            el('strong', null, brief(r)), el('small', null, short(r)), used(r) ? el('i', { style: { width: used(r) * 100 + '%' } }) : null)),
            all.length > SHOWN ? el('li', { className: 'gc-more' }, '+' + (all.length - SHOWN) + ' more below') : null) : null)
      }), el('div', { className: 'gc-lens', 'aria-hidden': true })),
    el('div', { className: 'gc-foot' }, el('span', null, state.on && now ? ['Watching ', el('b', { key: 'b' }, brief(now)), caption(now)] : null),
      state.on && list.length > 1 ? el('button', { type: 'button', onClick: () => setPaused(!paused) }, paused ? 'Play' : 'Pause') : null))
}

function Speed({ s }) {
  const shown = [...s.laggards, ...s.quickest], most = Math.max(1, ...shown.map(r => r.days))
  const typical = (n, days, what) => n > 1 ? 'Typical time to ' + what + ': ' + plural(days, 'day') + '. ' : ''
  const list = (title, rows, total) => rows.length ? el('div', null,
    el('h3', { style: { fontSize: 13, fontWeight: 650, margin: '16px 0 4px' } }, title + (total > rows.length ? ' (' + rows.length + ' of ' + total + ')' : '')),
    el(Bars, null, rows.map(r => el(Bar, { key: r.ref, name: r.company, small: r.kind + ' · ' + (r.late ? plural(r.late, 'day') + ' late, ' : '') + r.note,
      parts: [['intime', r.days - r.late], ['late', r.late]], most, end: plural(r.days, 'day'),
      says: r.company + ', ' + r.kind + ': ' + plural(r.days, 'day') + ' since it was sent' + (r.late ? ', ' + plural(r.late, 'day') + ' past the deadline' : '') + ', ' + r.note })))) : null
  return el(Section, { title: 'Who is slow, who is quick' },
    el('p', { style: { ...soft, maxWidth: '65ch', marginBottom: 8 } }, shown.length
      ? 'Days from sending a request to the first answer, or to today if there is none. ' + typical(s.answers, s.answer_days, 'an answer') + typical(s.closes, s.close_days, 'close')
      : 'Nothing to compare yet. A company appears here when it answers or misses its deadline.'),
    shown.length ? el(Key, { items: [['intime', 'Within the deadline'], ['late', 'Past the deadline']] }) : null,
    list('Furthest past the deadline', s.laggards, s.laggards_total), list('Quickest to answer', s.quickest, s.quickest_total))
}

function Content({ d }) {
  const charts = d.stages && d.speed  // absent when the backend is older than this page
  const stage = r => !charts ? null : r.state === 'dropped' ? 'Dropped' : r.state === 'done' ? null : d.stages.find(s => s.id === r.stage).label
  return el('div', null,
    el(Jobs, { j: d.jobs }),
    charts && d.requests.length ? el(Route, { d }) : null,
    charts && d.requests.length ? el(Speed, { s: d.speed }) : null,
    charts ? null : el('p', { style: { ...soft, marginTop: 24 } }, 'The charts need a newer backend. Update the plugin where Hermes runs, then restart its dashboard process.'),
    el(Section, { title: 'Requests' }, d.requests.length
      ? el(Table, { head: ['Company', 'Status', 'Next step', 'Deadline', 'Work'], rows: d.requests.map(r => [
          [el('div', null, r.company, el('div', { style: { ...soft, fontSize: 12 } }, r.kind + ' · ' + r.ref))],
          [el('div', null, STATUS[r.status][0], el('div', { style: { ...soft, fontSize: 12, fontWeight: 400 } }, stage(r))), { color: STATUS[r.status][1], fontWeight: 600 }], [r.next], [deadline(r), { whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }], [r.hours ? r.hours + ' h' : '–', num]]) })
      : el('p', { style: soft }, 'No requests yet. In a chat, say: "Use the gdpr-chaser skill to check my email for data breach notices."')),
    d.activity.length ? el(Section, { title: 'Recent activity' },
      el(Table, { rows: d.activity.map(a => [[a.date, { ...soft, whiteSpace: 'nowrap' }], [a.company], [a.text]]) })) : null)
}

function Problem({ error }) {
  return el('div', { style: { marginTop: 24, fontSize: 14, lineHeight: 1.6, maxWidth: '65ch' } },
    el('p', null, 'The page is installed, but its backend did not answer.'),
    el('p', null, 'Run "hermes plugins enable gdpr-chaser" where Hermes runs, then restart its dashboard process. Restarting the gateway does not reload this page.'),
    el('p', { style: soft }, String((error && error.message) || error)))
}

function Dashboard() {
  const { data, error, isLoading, refetch } = useQuery({ queryKey: [ID, 'snapshot'], queryFn: () => CTX.rest('/snapshot'), refetchInterval: 30000 })
  const state = data && watch(data)
  return el('div', { style: { ...THEME, height: '100%', overflowY: 'auto', color: 'var(--ui-text-primary)', padding: 24 } }, el('style', null, CSS),
    el('div', { style: { maxWidth: 1000, margin: '0 auto' } },
      el('header', { style: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16 } },
        el('div', { style: { display: 'flex', flexWrap: 'wrap', alignItems: 'baseline', gap: '2px 16px' } }, el('h1', { style: { fontSize: 16, fontWeight: 650 } }, 'GDPR Chaser'),
          state ? el('span', { className: 'gc-watch ' + state.cls }, state.text) : null),
        el(Button, { variant: 'outline', onClick: () => refetch() }, 'Refresh')),
      data ? el(Content, { d: data }) : null,
      error ? (data ? el('p', { style: soft }, 'The last refresh failed, so these figures may be old.') : el(Problem, { error })) : null,
      isLoading ? el('p', { style: { ...soft, marginTop: 24 } }, 'Loading your requests…') : null))
}

export default {
  id: ID,
  name: 'GDPR Chaser',
  register(ctx) {
    CTX = ctx
    ctx.register({ id: 'page', area: ROUTES_AREA, data: { path: ROUTE }, render: () => el(Dashboard) })
    ctx.register({ id: 'nav', area: SIDEBAR_NAV_AREA, order: 87, data: { path: ROUTE, label: 'GDPR Chaser', codicon: 'law' } })
    ctx.register({ id: 'open', area: PALETTE_AREA, data: { id: ID + '.open', label: 'Open GDPR Chaser', keywords: ['gdpr', 'privacy', 'jobs', 'breach'], run: () => host.navigate(ROUTE) } })
  }
}
