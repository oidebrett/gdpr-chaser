// GDPR Chaser: a read-only Hermes Desktop page. The data comes from dashboard/plugin_api.py, which reads ~/.gdpr-chaser.
// Hermes loads this file as it is: no JSX, and imports only from the plugin SDK and React.
import { Button, host, useQuery, ROUTES_AREA, SIDEBAR_NAV_AREA, PALETTE_AREA } from '@hermes/plugin-sdk'
import { createElement } from 'react'

const ID = 'gdpr-chaser'
const ROUTE = '/gdpr-chaser'
let CTX = null

const el = (tag, props, ...kids) => createElement(tag, props || null, ...kids.map(k => k === false ? null : k))
const plural = (n, one, many) => n.toLocaleString() + ' ' + (n === 1 ? one : many || one + 's')
const soft = { color: 'var(--ui-text-tertiary)', fontSize: 13 }
const num = { textAlign: 'right', fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }
const STATUS = { late: ['Late', 'var(--ui-red)'], you: ['Needs you', 'var(--ui-orange)'], waiting: ['Waiting', undefined], closed: ['Closed', 'var(--ui-text-tertiary)'] }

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
    el('div', { style: { display: 'flex', flexWrap: 'wrap', alignItems: 'baseline', columnGap: 14, color: 'var(--ui-green)' } },
      el('span', { style: { fontSize: 'clamp(64px, 12vw, 128px)', lineHeight: 1, letterSpacing: '-0.04em', fontWeight: 750, fontVariantNumeric: 'tabular-nums' } }, j.display),
      el('span', { style: { fontSize: 24, fontWeight: 650 } }, 'estimated full-time human ' + (j.display === '1.0' ? 'job' : 'jobs'))),
    el('p', { style: { fontSize: 14, margin: '10px 0' } }, j.hours
      ? 'Answering you took companies about ' + plural(j.hours, 'hour') + ' of human work in the last 12 months.' + (j.hours_coming ? ' They still owe you about ' + plural(j.hours_coming, 'hour') + '.' : '')
      : 'Companies have not had to do any work for you yet. This starts when you send your first request.'),
    el('div', { role: 'img', 'aria-label': (j.share_of_next * 100).toFixed(1) + '% of the way to the next whole job',
      style: { display: 'flex', height: 12, borderRadius: 6, overflow: 'hidden', background: 'var(--ui-stroke-tertiary)' } }, bit(j.share_of_next, 1), bit(j.share_coming, 0.4)),
    el('div', { style: { ...soft, display: 'flex', justifyContent: 'space-between', gap: 16, marginTop: 6 } },
      el('span', null, 'Solid: done. Faint: still owed.'), el('span', null, 'Next whole job: ' + j.hours_per_job.toLocaleString() + ' hours')),
    j.people_for_one ? el('p', { style: { fontSize: 14, margin: '10px 0' } }, plural(j.people_for_one, 'person', 'people') + ' with requests like yours would keep one full-time job filled.') : null,
    el('details', { style: { ...soft, marginTop: 10 } }, el('summary', { style: { cursor: 'pointer' } }, 'How this is estimated'),
      el('p', { style: { margin: '8px 0', maxWidth: '65ch' } }, j.note),
      j.lines.length ? el('div', { style: { maxWidth: 520 } }, el(Table, { rows: j.lines.map(l => [[l.label], [l.count, num], [l.hours + ' h', num]]) })) : null,
      el('p', { style: { margin: '8px 0', maxWidth: '65ch' } }, 'One job is ' + j.hours_per_job.toLocaleString() + ' hours a year. '
        + (j.survey.answers ? 'At the ' + j.survey.hours_each + ' hours per request reported in a ' + j.survey.source + ', the answers alone would be ' + j.survey.display + ' jobs.'
          : 'For comparison, a ' + j.survey.source + ', reported ' + j.survey.hours_each + ' hours per access request.'))))
}

function Content({ d }) {
  const c = d.counts
  return el('div', null,
    el(Jobs, { j: d.jobs }),
    el('dl', { style: { display: 'flex', flexWrap: 'wrap', gap: '12px 40px', marginTop: 28, padding: '16px 0', borderTop: '1px solid var(--ui-stroke-secondary)', borderBottom: '1px solid var(--ui-stroke-secondary)' } },
      [['Need you', c.needs_you], ['Late', c.late], ['Waiting', c.waiting], ['Closed', c.closed], ['Complaints', c.complaints]].map(([label, value]) =>
        el('div', { key: label, style: { display: 'flex', flexDirection: 'column-reverse' } }, el('dt', { style: soft }, label),
          el('dd', { style: { fontSize: 24, fontWeight: 650, lineHeight: 1.2, fontVariantNumeric: 'tabular-nums' } }, value)))),
    el(Section, { title: 'Requests' }, d.requests.length
      ? el(Table, { head: ['Company', 'Status', 'Next step', 'Deadline', 'Work'], rows: d.requests.map(r => [
          [el('div', null, r.company, el('div', { style: { ...soft, fontSize: 12 } }, r.kind + ' · ' + r.ref))],
          [STATUS[r.status][0], { color: STATUS[r.status][1], fontWeight: 600 }], [r.next], [deadline(r), { whiteSpace: 'nowrap', fontVariantNumeric: 'tabular-nums' }], [r.hours ? r.hours + ' h' : '–', num]]) })
      : el('p', { style: soft }, 'No requests yet. In a chat, say: "Use the gdpr-chaser skill to check my email for data breach notices."')),
    d.activity.length ? el(Section, { title: 'Recent activity' },
      el(Table, { rows: d.activity.map(a => [[a.date, { ...soft, whiteSpace: 'nowrap' }], [a.company], [a.text]]) })) : null)
}

function Problem({ error }) {
  return el('div', { style: { marginTop: 24, fontSize: 14, lineHeight: 1.6, maxWidth: '65ch' } },
    el('p', null, 'The page is installed, but its backend did not answer.'),
    el('p', null, 'Run "hermes plugins enable gdpr-chaser" in a terminal, then "hermes gateway restart".'),
    el('p', { style: soft }, String((error && error.message) || error)))
}

function Dashboard() {
  const { data, error, isLoading, refetch } = useQuery({ queryKey: [ID, 'snapshot'], queryFn: () => CTX.rest('/snapshot'), refetchInterval: 30000 })
  return el('div', { style: { height: '100%', overflowY: 'auto', color: 'var(--ui-text-primary)', padding: 24 } },
    el('div', { style: { maxWidth: 1000, margin: '0 auto' } },
      el('header', { style: { display: 'flex', justifyContent: 'space-between', alignItems: 'center', gap: 16 } },
        el('h1', { style: { fontSize: 16, fontWeight: 650 } }, 'GDPR Chaser'),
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
