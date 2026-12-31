// GDPR Chaser: a read-only Hermes Desktop page. The data comes from dashboard/plugin_api.py, which reads ~/.gdpr-chaser.
// Hermes loads this file as it is: no JSX, and imports only from the plugin SDK and React.
import { Button, host, useQuery, ROUTES_AREA, SIDEBAR_NAV_AREA, PALETTE_AREA } from '@hermes/plugin-sdk'
import { createElement, useEffect, useRef } from 'react'

const ID = 'gdpr-chaser'
const ROUTE = '/gdpr-chaser'
let CTX = null

const el = (tag, props, ...kids) => createElement(tag, props || null, ...kids.map(k => k === false ? null : k))
// The drawing shared with the local page says "class", as HTML does.
const h = (tag, props, ...kids) => { const { class: className, ...rest } = props || {}; return createElement(tag, className ? { className, ...rest } : rest, ...kids) }
const plural = (n, one, many) => n.toLocaleString() + ' ' + (n === 1 ? one : many || one + 's')
const soft = { color: 'var(--ui-text-tertiary)', fontSize: 13 }
const num = { textAlign: 'right', fontVariantNumeric: 'tabular-nums', whiteSpace: 'nowrap' }
const STATUS = { late: ['Late', 'var(--ui-red)'], you: ['Needs you', 'var(--ui-orange)'], waiting: ['Waiting', undefined], closed: ['Closed', 'var(--ui-text-tertiary)'] }
// Chart fills, checked for colour-blind readers in light and dark. The theme's own orange and red are for text.
const FILL = { late: '#c8372d', intime: 'var(--ui-text-tertiary)' }
const THEME = { '--gc-line': 'var(--ui-stroke-secondary)', '--gc-soft': 'var(--ui-text-tertiary)', '--gc-green': '#2f8a52', '--gc-ink': 'var(--ui-text-primary)', '--gc-ground': 'color-mix(in srgb, currentColor 4%, transparent)', '--gc-paper': 'var(--ui-bg-editor)' }
const CSS = `
/* route */
.gc-scene{container-type:inline-size;margin-top:28px}
.gc-scene h2,.gc-route h2{font-size:22px;font-weight:650;line-height:1.25;letter-spacing:-.01em;margin:0 0 4px;text-wrap:balance}
.gc-board{display:grid;grid-template-columns:minmax(0,1fr) 300px;margin-top:14px;border:1px solid var(--gc-line);border-radius:14px;overflow:hidden;background:var(--gc-paper)}
.gc-board.gc-alone{grid-template-columns:1fr}
.gc-stage{position:relative;min-height:520px;background:radial-gradient(circle at 50% 50%,color-mix(in srgb,var(--gc-green) 13%,transparent),transparent 62%),var(--gc-ground)}
.gc-spokes{position:absolute;inset:0;width:100%;height:100%}
.gc-spokes line{stroke:var(--gc-line);stroke-width:2;stroke-dasharray:2 6;stroke-linecap:round;vector-effect:non-scaling-stroke}
.gc-spokes .gc-now{stroke:var(--gc-green);stroke-dasharray:6 6}
.gc-on .gc-spokes .gc-now{animation:gc-march .7s linear infinite}
.gc-on .gc-spokes .gc-now.gc-in{animation-direction:reverse}
.gc-post{position:absolute;left:50%;top:50%;width:22px;height:15px;margin:-7px 0 0 -11px;border-radius:2px;opacity:0;background:linear-gradient(to top right,transparent 46%,#fff 46% 54%,transparent 54%) left/50% 60% no-repeat,linear-gradient(to top left,transparent 46%,#fff 46% 54%,transparent 54%) right/50% 60% no-repeat,var(--gc-green)}
.gc-on .gc-post.gc-now{animation:gc-post 1.4s cubic-bezier(.5,0,.3,1) infinite}
.gc-on .gc-post.gc-now.gc-in{animation-direction:reverse}
.gc-hub{position:absolute;left:50%;top:50%;width:270px;height:270px;transform:translate(-50%,-50%)}
.gc-hub svg{display:block;width:100%;height:100%;overflow:visible}
.gc-disc{fill:var(--gc-paper);stroke:var(--gc-line)}
.gc-ticks line{stroke:var(--gc-green);stroke-width:3;stroke-linecap:round;opacity:.16}
.gc-on .gc-ticks line{animation:gc-sweep 2.8s linear infinite;animation-delay:calc(var(--i)*46.667ms - 2.8s)}
.gc-agent circle{fill:#fff;stroke:#d9dfda;stroke-width:1.5;transition:stroke .3s}
.gc-agent.gc-now circle{stroke:#2f8a52;stroke-width:3.5}
.gc-cap{transform:translate(var(--cap-x,57px),var(--cap-y,30px));transition:transform .7s cubic-bezier(.4,0,.2,1)}
.gc-asleep .gc-agent{opacity:.45}.gc-asleep .gc-cap{display:none}
.gc-hub p{position:absolute;left:0;right:0;top:47%;transform:translateY(-50%);margin:0;text-align:center;font-size:12px;line-height:1.3;color:var(--gc-soft)}
.gc-hub p b{display:block;font-size:14px;font-weight:650;color:var(--gc-ink)}
.gc-task{position:absolute;left:var(--x);top:var(--y);transform:translate(-50%,-50%);box-sizing:border-box;width:172px;padding:9px 12px 10px;border:1px solid var(--gc-line);border-radius:10px;background:var(--gc-paper);transition:border-color .3s,box-shadow .3s}
.gc-task b{display:block;font-size:28px;font-weight:700;line-height:1.1;font-variant-numeric:tabular-nums}
.gc-task span{display:block;font-size:13px;font-weight:600;line-height:1.35}
.gc-task small{display:block;margin-top:2px;font-size:12px;line-height:1.3;color:var(--gc-soft);overflow-wrap:anywhere}
.gc-task.gc-now{border-color:var(--gc-green);box-shadow:0 0 0 3px color-mix(in srgb,var(--gc-green) 28%,transparent)}
.gc-task.gc-now b{color:var(--gc-green)}
.gc-human{display:flex;flex-direction:column;justify-content:space-between;gap:14px;box-sizing:border-box;padding:22px 24px 20px;color:#fff;background:#17492b;transition:background .4s}
.gc-human.gc-now{background:#1f6b3a}
.gc-human strong{display:block;font-size:84px;font-weight:750;line-height:.9;letter-spacing:-.045em;font-variant-numeric:tabular-nums}
.gc-human strong.gc-long{font-size:50px}
.gc-human h3{margin:10px 0 0;font-size:18px;font-weight:650;line-height:1.25;color:inherit;text-wrap:balance}
.gc-human p{margin:0;font-size:13px;line-height:1.45;color:#d5e8db}
.gc-crew{display:flex;align-items:flex-end;gap:10px}
.gc-crew svg{flex:none;width:58px;height:140px}
.gc-crew svg.gc-small{width:29px;height:70px}
.gc-crew p{flex:1}.gc-crew.gc-many{flex-wrap:wrap}.gc-many p{flex-basis:100%}
.gc-body{fill:#2f6d46}.gc-now .gc-body{fill:#36875a}
.gc-owed{fill:#8fc7a3}.gc-done{fill:#fff}
.gc-foot{display:flex;justify-content:space-between;align-items:center;gap:16px;min-height:44px;font-size:13px;color:var(--gc-soft)}
.gc-foot button{font:inherit;color:inherit;background:none;border:0;padding:4px 0;cursor:pointer;text-decoration:underline;text-underline-offset:3px}
.gc-route{container-type:inline-size;margin-top:28px;padding-top:28px;border-top:1px solid var(--gc-line)}
.gc-track{display:grid;grid-template-columns:var(--cols);margin-top:20px}
.gc-stop{position:relative;min-width:0;padding:22px 12px 0 0}
.gc-stop::before{content:'';position:absolute;top:5px;left:12px;right:0;height:2px;background:var(--gc-line)}
.gc-stop:last-child::before{display:none}
.gc-stop::after{content:'';position:absolute;top:0;left:0;width:12px;height:12px;border-radius:50%;box-sizing:border-box;border:2px solid var(--gc-line);background:var(--gc-ground)}
.gc-has::after{border-color:var(--gc-green);background:var(--gc-green)}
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
.gc-watch{display:inline-flex;align-items:center;gap:8px;font-size:13px;color:var(--gc-soft)}
.gc-watch::before{content:'';width:8px;height:8px;border-radius:50%;background:var(--gc-soft)}
.gc-watch.gc-on::before{background:var(--gc-green);animation:gc-pulse 2s ease-out infinite}
.gc-watch.gc-stale::before{background:#d08a00}
.gc-how{font-size:13px;color:var(--gc-soft)}
.gc-how summary{cursor:pointer;margin:0;font-size:13px}
.gc-how p{margin:8px 0;max-width:65ch}
.gc-how table{width:100%;max-width:520px;border-collapse:collapse;font-size:13px}
.gc-how td{padding:6px 0;border-bottom:1px solid var(--gc-line)}
.gc-how td+td{text-align:right;font-variant-numeric:tabular-nums}
@keyframes gc-march{to{stroke-dashoffset:-12}}
@keyframes gc-post{0%{left:50%;top:50%;opacity:0}25%,75%{opacity:1}to{left:var(--x);top:var(--y);opacity:0}}
@keyframes gc-sweep{0%{opacity:1}45%,to{opacity:.16}}
@keyframes gc-pulse{0%{box-shadow:0 0 0 0 color-mix(in srgb,var(--gc-green) 55%,transparent)}70%,to{box-shadow:0 0 0 8px transparent}}
@container (max-width:920px){.gc-board{grid-template-columns:minmax(0,1fr) 264px}.gc-human{padding-left:20px;padding-right:20px}}
@container (max-width:840px){
.gc-board{grid-template-columns:1fr}
.gc-track{grid-template-columns:1fr}
.gc-stop{display:grid;grid-template-columns:1fr auto;align-items:baseline;padding:0 0 14px 26px}
.gc-stop ul{grid-column:1/-1}
.gc-stop b{font-size:15px;order:1}
.gc-stop h3{min-height:0}
.gc-stop ul{order:2}
.gc-stop::before{top:16px;bottom:-4px;left:5px;right:auto;width:2px;height:auto}
.gc-stop::after{top:4px}
}
@container (max-width:560px){
.gc-stage{display:grid;grid-template-columns:1fr 1fr;gap:8px;height:auto;padding:16px 12px}
.gc-spokes,.gc-post{display:none}
.gc-hub{position:relative;left:auto;top:auto;transform:none;grid-column:1/-1;justify-self:center;margin-bottom:8px}
.gc-task{position:static;transform:none;width:auto}
}
@media (prefers-reduced-motion:reduce){.gc-scene *,.gc-scene *::before,.gc-scene *::after,.gc-watch::before{animation:none!important;transition:none!important}}
/* end route */
`

// The scene: one agent on its round, and the human work it adds up to. Every figure is on record. The movement shows the round, not live activity.
const STALE = 8      // days without a run before the page stops saying that anyone is on watch: the check is weekly
const STEP = 2800    // milliseconds at each stop
const DAY = 86400000
// Where each task sits, in percent of the stage, and whether the post comes in to the agent.
const PLACES = { write: [50, 12], send: [84, 22], watch: [84, 78], reply: [50, 88, true], chase: [16, 78], complain: [16, 22], human: [100, 50] }
const PERSON = 'M29 0a13 13 0 1 1 0 26a13 13 0 1 1 0-26M16 30h26a12 12 0 0 1 12 12v38a5 5 0 0 1-10 0v-32h-2v86a6 6 0 0 1-12 0v-48h-2v48a6 6 0 0 1-12 0v-86h-2v32a5 5 0 0 1-10 0v-38a12 12 0 0 1 12-12z'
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
function thesis(d) {
  const open = d.requests.filter(r => r.status !== 'closed'), chasing = new Set(open.filter(r => r.sent).map(r => r.company)).size
  return !open.length ? 'My Agent has nothing to chase.' : !watch(d).on ? 'My Agent is not on watch. Ask it to check on the requests.'
    : chasing ? 'My Agent is chasing ' + plural(chasing, 'company', 'companies') + ' for me.' : 'My Agent is ready to go. ' + plural(open.length, 'letter waits', 'letters wait') + ' for a yes.'
}
// Draw a person whose height is one full-time year: white is work done, light green is work still owed.
function person(done, owed, small) {
  const part = (cls, from, to) => to > from ? h('path', { class: cls, d: PERSON, style: { clipPath: 'inset(' + (100 - to * 100) + '% 0 ' + from * 100 + '% 0)', transformBox: 'fill-box' } }) : null
  const line = share => share > 0 ? Math.max(.02, share) : 0
  return h('svg', { class: small ? 'gc-small' : null, viewBox: '0 0 58 140', 'aria-hidden': 'true' }, h('path', { class: 'gc-body', d: PERSON }),
    part('gc-owed', line(done), Math.min(1, line(done) + line(owed))), part('gc-done', 0, line(done)))
}
function human(j) {
  const whole = Math.floor(j.value), full = Math.min(whole, 4)
  return h('div', { class: 'gc-human', 'data-task': 'human' },
    h('div', null, h('strong', { class: j.display.length > 5 ? 'gc-long' : null }, j.display), h('h3', null, 'estimated full‑time human ' + (j.display === '1.0' ? 'job' : 'jobs'))),
    h('div', { class: 'gc-crew' + (full > 1 ? ' gc-many' : '') }, ...Array.from({ length: full }, () => person(1, 0, true)), person(j.share_of_next, j.share_coming, full > 0),
      h('p', null, (whole > full ? 'And ' + (whole - full) + ' more. ' : '') + 'One whole person is ' + j.hours_per_job.toLocaleString() + ' hours, a full-time year. White is done, light green is still owed.')),
    h('p', null, (j.hours
      ? 'Answering you took companies about ' + plural(j.hours, 'hour') + ' of human work in the last 12 months.' + (j.hours_coming ? ' They still owe you about ' + plural(j.hours_coming, 'hour') + '.' : '')
      : 'Companies have not had to do any work for you yet. This starts when you send your first request.')
      + (j.people_for_one ? ' ' + plural(j.people_for_one, 'person', 'people') + ' with requests like yours would keep one full-time job filled.' : '')))
}
// The agents' own marks, to say which ones can run this. From @lobehub/icons-static-svg 1.107.0, MIT licence, copyright LobeHub. The marks belong to their owners.
const AGENTS = [
  ['OpenClaw', 57, 52, [['M12 2.568c-6.33 0-9.495 5.275-9.495 9.495 0 4.22 3.165 8.44 6.33 9.494v2.11h2.11v-2.11s1.055.422 2.11 0v2.11h2.11v-2.11c3.165-1.055 6.33-5.274 6.33-9.494S18.33 2.568 12 2.568z', '#df3d3d'], ['M3.56 9.953C.396 8.898-.66 11.008.396 13.118c1.055 2.11 3.164 1.055 4.22-1.055.632-1.477 0-2.11-1.056-2.11z', '#df3d3d'], ['M20.44 9.953c3.164-1.055 4.22 1.055 3.164 3.165-1.055 2.11-3.164 1.055-4.22-1.055-.632-1.477 0-2.11 1.056-2.11z', '#df3d3d'], ['M5.507 1.875c.476-.285 1.036-.233 1.615.037.577.27 1.223.774 1.937 1.488a.316.316 0 01-.447.447c-.693-.693-1.279-1.138-1.757-1.361-.475-.222-.795-.205-1.022-.069a.317.317 0 01-.326-.542zM16.877 1.913c.58-.27 1.14-.323 1.616-.038a.317.317 0 01-.326.542c-.227-.136-.547-.153-1.022.069-.478.223-1.064.668-1.756 1.361a.316.316 0 11-.448-.447c.714-.714 1.36-1.218 1.936-1.487z', '#FF4D4D'], ['M8.835 9.109a1.266 1.266 0 100-2.532 1.266 1.266 0 000 2.532zM15.165 9.109a1.266 1.266 0 100-2.532 1.266 1.266 0 000 2.532z', '#050810'], ['M9.046 8.16a.527.527 0 100-1.056.527.527 0 000 1.055zM15.376 8.16a.527.527 0 100-1.055.527.527 0 000 1.054z', '#00E5CC']]],
  ['Hermes', 143, 52, [['M5.94 12.84c.12-.04.28.02.37.14q.04.06.05.14l-.04.05-.36-.3zM8.4 9.4q.3-.05.58-.05l.15.03.6.22.08.06-.02.02-.25-.09-.32-.1c-.25-.04-.25-.04-.3 0l.58.14.83.41q.07.04.1.1.04.09.12.07l.21-.02-.04.08c.05.08.14.02.22.07-.08.13-.25.09-.34.2l.07.07-.12.09c0 .1-.04.16-.31.24l.03.09-.2.04.07.12h-.25v.14l-.25-.03-.05.12q-.05 0-.08-.02-.1-.07-.2 0-.03.03-.09.02l-.07-.05c-.1.1-.1.1-.2 0q-.09.1-.19.02c-.06.02-.12-.02-.18-.02q-.1 0-.13-.07l-.13.04c-.01-.24-.2-.2-.34-.2q.01-.11.1-.1l.15.02q.24.1.5.14.3.04.6-.02c.27-.05.52-.14.7-.36q.08-.1.12-.2.04-.05-.02-.11a1 1 0 0 0-.38-.22q.03.17-.11.22v.03c.08.12.08.16-.01.27l-.22.21a.5.5 0 0 1-.64-.05l-.13-.15c-.08-.1-.08-.11-.03-.24-.17-.08-.13-.22-.1-.36q0-.07.04-.17l-.09.04a1 1 0 0 0-.31.35l-.02.05-.05.04-.05-.05-.01-.06h-.13l.06-.17-.04-.05.1-.28-.12.05h-.1l.01-.1c.15-.21.3-.42.6-.47', '#111'], ['M8.06 10.79q-.01-.07.04-.06l.03.06q-.02.06-.07 0', '#111'], ['M11.98 0a7 7 0 0 1 1.42.07 9 9 0 0 1 2.55.79 7.3 7.3 0 0 1 2.94 2.64q.45.7.74 1.48.35.82.63 1.68c.2.65.32 1.32.45 2l.3 1.5q.23 1.1.49 2.17.28 1.2.63 2.41l.28 1.07q.17.66.25 1.33.05.4.08.83a8 8 0 0 1-.02.88q-.05.63-.23 1.22a5 5 0 0 1-.91 1.64l-.13.16.02.02.12-.06q.3-.21.54-.5.6-.68.97-1.52a3.6 3.6 0 0 0 .33-1.72 3 3 0 0 0-.3-1.22q-.02-.03-.03-.12l.1.08q.16.18.31.4c.33.49.46 1.04.49 1.63a4 4 0 0 1-.47 1.97 4 4 0 0 1-1.53 1.5l-.6.32a.7.7 0 0 0-.31.36.5.5 0 0 0-.03.4v.15q-.02.12-.13.16-.1 0-.15-.12l-.06-.23q-.07-.46-.31-.87a4 4 0 0 0-.73-.91 2 2 0 0 0-.9-.52 4 4 0 0 0-.69-.14c-.07 0-.15-.04-.22.01l.54.18a4.4 4.4 0 0 1 1.97 1.62q.16.22.23.5l.07.37q.02.09-.06.14c-.04.03-.12.04-.16 0l-.08-.15q-.03-.12-.08-.22a7 7 0 0 0-1.42-1.67 2 2 0 0 0-.54-.32c-.37-.11-.75-.2-1.15-.15l-.64.05a2 2 0 0 0-.73.28 5 5 0 0 0-.84.72q-.49.52-.95 1.05-.23.23-.32.53v.05a.1.1 0 0 1-.1.08h-.3q-.09-.01-.08-.1l.07-.32q.11-.48.37-.92.02-.06.1-.08l.01.05.03.08c.28-.43.57-.83 1-1.13q.42-.3.89-.55h-.1l-.49.13q-.6.2-1.1.56-.23.14-.42.34a7 7 0 0 0-1.07 1.76l-.04.12a.1.1 0 0 1-.07.06h-.5q-.07-.02-.03-.08l.37-.42c.28-.28.58-.53.78-.88l.1-.14c.23-.33.54-.6.81-.9l.26-.24.08-.08-.02-.03-.13.04-.1.05-.75.44c-.4.23-.82.43-1.2.7q-.44.29-.9.54l-.07.03c-.02-.14.14-.2.1-.34l-.08.04q-.17.14-.33.3-.22.23-.42.48l-.38.43a.2.2 0 0 1-.11.06H8.76l.02-.04q.06-.13.08-.28-.13-.03-.21.07l-.14.22q0 .03-.04.03h-.1q-.02 0 0-.04l.2-.26-.01-.03-.05.01-.52.28-.17.04H5.2q-.04-.02-.02-.05a3 3 0 0 0 .56-.6q.5-.75.67-1.64v-.09q-.07.06-.08.1a2 2 0 0 1-.34.42c-.28.25-.59.44-.98.46-.3.01-.59 0-.87-.13a1.3 1.3 0 0 1-.79-1.07c-.02-.17-.02-.17-.18-.22a4 4 0 0 1-1.2-.58 2.3 2.3 0 0 1-.8-1.13A4 4 0 0 1 1 18.23q0-.06.03-.1.04.03.05.06l.1.46q.12.54.5.92.4.38.92.53.54.2 1.07-.01a2 2 0 0 0 .62-.45q.48-.53.65-1.23v-.1h-.03l-.09.16q-.42.75-1.2 1.13a1.6 1.6 0 0 1-1.1.16 1.6 1.6 0 0 1-.98-.64 2 2 0 0 1-.36-.92 3 3 0 0 1 .02-.9c.05-.43.46-1.16.74-1.26l-.06.16-.13.34a2 2 0 0 0-.05.82q.05.33.2.6.23.37.63.47.16.02.34.02a.6.6 0 0 0 .38-.13q.25-.2.37-.49c.17-.37.24-.77.3-1.17q.09-.45.14-.9l.1-.84.08-.7.07-.68.07-.68.04-.42.03-.42.07-.75q0-.11-.09-.18a3 3 0 0 1-.5-.41l-.27-.35q-.04-.08-.12-.11a2 2 0 0 0 .27.6l.2.26c.06.08.18.11.23.22h-.06l-.22-.05a2.7 2.7 0 0 1-1.28-.82 3 3 0 0 1-.71-1.72 5 5 0 0 1 .01-1.06q.1-.9.45-1.74.24-.57.53-1.1.3-.6.76-1.08a10 10 0 0 1 1.73-1.45A13 13 0 0 1 9.3.49a17 17 0 0 1 2.67-.48m-1.85 22.83-.2.18q-.37.4-.67.87l-.04.1.09-.05.52-.57.28-.4q.04-.04.05-.11zm1.65-3.7a6 6 0 0 0-.65.6l-.37.38a1 1 0 0 1-.38.25 1 1 0 0 1-.46.1h-.15l.06.14.45.72q.21.33.4.67.09.19.15.4c.08.03.14-.02.2-.05q.45-.2.87-.41.33-.14.64-.31.52-.32 1.02-.68l.04-.05-.06-.04q-.4-.2-.77-.49a5 5 0 0 1-.5-.42 2 2 0 0 1-.41-.65zm-5.84.27-.14.3a3 3 0 0 1-.55 1q-.3.37-.76.5a3 3 0 0 1-.7.06h-.16l.04.1q.15.21.4.29.22.06.5.02.26-.05.48-.23.35-.31.53-.73.25-.56.35-1.15zm14.94-4.59.03.1.07.47.08.66q.04.52-.01 1.03-.05.48-.12.95a6 6 0 0 1-.46 1.52l-.02.08.1-.06.24-.26q.4-.46.6-1.04.27-.75.15-1.53a8 8 0 0 0-.6-1.88l-.03-.06zM5.8 8.3l.02.15.37.75c.03.05.07.1.03.17q-.42.07-.88.25l.14.09c.04.03.1.06.09.12-.01.03-.08.05-.12.07l.07.04q.26.13.44.36.23.29.2.65-.12.7-.7 1.13l-.16.12a.24.24 0 0 0-.1.25l.05.2q.14.28.38.48.13.12.22.26a.4.4 0 0 1 .02.38l-.07.15q-.05.08.02.16l.11.14q.05.08.15.05a.5.5 0 0 1 .33-.01q.23.08.45.21l.4.22q.1.05.22.03.1-.04.14.07.03.1-.07.14l-.21.09q-.14.06-.32.07c-.01-.1.11-.08.13-.15-.2-.13-.64-.15-.8-.04q.1.16-.1.31c-.13-.1-.02-.2 0-.3a.2.2 0 0 0-.24.17c-.02.1.06.22.17.23l.33-.01c.06 0 .12-.03.2 0-.1.12-.25.12-.36.19 0 .05.07.08.02.13s-.1 0-.13-.03l-.23-.2a.5.5 0 0 1-.16-.31l-.04-.17q-.05-.12.03-.2l-.04-.06a1 1 0 0 1-.2-.37q-.09-.21.05-.38.04-.04.06-.1l.05-.17q.01-.24-.18-.38a1.5 1.5 0 0 1-.46-.56l-.04-.02-.02.04-.06.55q0 .57.17 1.1.17.62.48 1.18l.82 1.5q.08.15.2.27.31.29.73.27l.6-.02q.45-.05.89-.12l.54-.08c.21-.02.38.08.53.21a6 6 0 0 1 1 1.37q.06.14.14.03l.4-.36q.1-.08.07-.21a4 4 0 0 1-.09-.8l.02-.47q.01-.33.06-.67a59 59 0 0 1 .36-2.3l.27-1.47q.1-.52.16-1.05.05-.41.06-.82V9.58c-.03-.14-.01-.16-.17-.2l-.6-.1c-.15-.02-.21-.05-.22-.19l-.05-.14q0-.04-.04-.1l-.03.27q0 .13-.12.12L11 9.23q-.71-.01-1.42.03-.15.01-.23-.1l-.13-.19c-.07-.08-.09-.1-.19-.06l-.58.21a3 3 0 0 0-.67.4 1 1 0 0 1-.33.16l-.12.02.04-.15.2-.31.08-.1-.01-.02-.2.04q-.23.05-.44.12-.22.07-.39-.07a4 4 0 0 1-.73-.79zm8.59 8.96-.15.1-.66.4-.27.18q-.13.1-.07.28l.15.29q.07.13.21.15l.34-.02c.21-.05.37-.2.53-.35a.3.3 0 0 0 .08-.31l-.12-.55q0-.07-.04-.17m-.26-2.4-.32.9q-.23.65-.44 1.33l.07-.02.78-.48q.09-.05.07-.14l-.03-.4-.07-.88-.03-.31zm3.08-8.14.1.29.24.71.58 1.96.56 1.89.34 1.14.19.8.13.64c.03.1.02.23.07.33h.03l-.07-.37-.11-.64-.05-.2-.29-1.2-.62-2.04-.48-1.65-.23-.7-.12-.33-.11-.32-.13-.32zm-10.99 7.6q-.1-.02-.13.08a.4.4 0 0 0 .41 0zm-.99-2.33q-.05-.06-.07 0-.02.04-.01.12c.08-.04.08-.04.08-.12m.06-1.19a.1.1 0 0 0-.09.06l-.02.1q0 .24.03.46l.06.22q.1.2.29.1.08-.03.02-.1l-.12-.22c-.02-.07-.07-.13-.04-.2.04-.1-.07-.12-.07-.2v-.14q.02-.06-.06-.08m-.01-.97a1 1 0 0 0-.47.13c-.08.05-.09.07-.05.16l.11.25c.07.12.1.13.21.08a1 1 0 0 1 .34-.05q.3.05.5.26l.1.08.02-.02c-.02-.1-.04-.23-.15-.27l-.51-.11h-.24c.24-.18.45-.05.69 0q-.12-.14-.23-.2T5.35 10c-.06-.03-.12-.08-.07-.17m10.23.33a1 1 0 0 0-.61.2l-.1.13.23.06.13-.04q.45-.19.9.03.18.07.37 0l-.05-.08a1 1 0 0 0-.45-.27c-.14-.05-.28-.03-.42-.03M7.99 6.48v.14l.24.96q.16.57.46 1.1.04.07.1.09a.4.4 0 0 0 .25-.05l-.47-.84q-.33-.68-.58-1.4M10.39.5q-.3-.02-.6.03a6 6 0 0 0-.7.15l-.85.28q-.06.01-.1.05.03.03.06.02A4 4 0 0 1 9.48.96q.29.04.57.1.67.16 1.26.55a6 6 0 0 1 1.82 1.82q.25.41.45.85a10 10 0 0 1 .7 2.4q.02.15.17.2.19.03.22.24-.01.15-.13.24a1 1 0 0 0-.27.36l.08-.04.24-.26a.6.6 0 0 0 .13-.34l.02-.15q.03-.16-.14-.16l-.07-.02q-.13-.01-.14-.13c-.03-.2 0-.35.25-.4q.12-.04.26-.05l.47-.07c.14 0 .19.04.23.17l.02.09c.02.18-.01.22-.14.28l-.08.05-.05.06c-.04.15.07.39.2.45l.68.32.07.02.02-.02-.05-.03a2 2 0 0 0-.54-.32l-.17-.07a.2.2 0 0 1-.13-.2q0-.13.13-.18l.06-.03c.1-.04.12-.07.11-.18v-.07l-.21-.88a10 10 0 0 0-.83-2.03 8 8 0 0 0-1.39-1.8A5 5 0 0 0 12.12.9a4 4 0 0 0-1.01-.33A6 6 0 0 0 10.4.5m6.73 5.95q0 .03.03.04l-.02-.05zM4.1 3.92h-.03l-.04.05L4 4l-.37.35q-.12.14-.26.25c-.29.22-.43.53-.55.86v.07l.05.17.07.03-.04.15-.18.49.02.08.23-.5A9 9 0 0 1 4.06 4l.02-.03.02-.04zm12.98 2.4v.05l.03.03v-.03l-.02-.03zM4.2 4.48l-.03.01q0 .03-.03.05l-.12.17c-.05.07-.12.05-.18.04q-.2-.04-.3.14l-.26.56q-.09.16-.12.36l.23.01h.22l-.07.26-.04.16h.02l.07-.15.2-.43c.02-.04.03-.1.12-.09v.13l-.03.14c.14.04.08.17.11.27.1-.02.1-.2.25-.15v.2l.02.01.44-1.06c-.13 0-.25-.02-.36.03q-.04.02-.11 0l.21-.42.03-.03v-.04l.01-.02-.03.02-.02.04-.04.04c-.12.15-.09.16-.25.1-.08-.03-.08-.03-.05-.14l.1-.15V4.5zm2.07-.67-.02.02q-.16.18-.28.37l-.46.73q-.22.31-.57.48h-.08l.03-.14.23-.52v-.02l-.04.02-.1.17a3 3 0 0 0-.43.95h.07c.18.02.19.02.26-.16a.3.3 0 0 1 .15-.15l.17-.07c.04-.01.09-.05.15-.03q-.01.08.01.15.05.09.05.19l.02.15.05-.1.43-1.17.33-.76.03-.09zm3.99-.34q0 .07.02.12l.12.48q.04.2.03.4l-.03.12c-.1-.06-.05-.16-.1-.22h-.13q-.01.13-.05.2-.1.13-.23.23-.07.05-.1-.02l-.05-.1-.17.1-.35.15c-.09.04-.1.05-.07.15l.04.22q.02.1.13.12.36.06.65.27c.06-.1.06-.1.17-.15l.1-.04q.1-.05.14.06l.07.15c.06-.14-.04-.26.02-.41.15.18.24.39.37.56l.02-.1V5.4q0-.06.03-.1h.03c.1.15.13.35.22.51v-.39q-.02-.06.04-.09c.08.04.12.14.22.16a5 5 0 0 0-.8-1.63q-.15-.2-.34-.4zm-2.67.7-.03.06-.18.56q-.05.16-.2.19l-.27.07q-.07.02-.12 0l-.03-.1c-.07.07-.08.08-.17.04l-.4-.2q-.06-.06-.16-.03l-.14.38c-.1.28-.09.24.1.45.04.05.1.03.15.03l.16-.04c.13-.01.26-.08.36-.01l.58-.18q.07-.03.1.05t.1.12c.03-.05-.02-.12.05-.17l.14.24zm.28.35c-.1 0-.1.01-.11.11v.12q.05.3.18.57l.02.01.08-.05q.06.08.15.09l.62.01q.14 0 .2.12c.02.03.02.08.09.07l-.08-.4q-.06-.3-.17-.59-.09.08-.18.05l-.14-.03zM18.12 2.8q.16.23.14.49c-.01.17.03.34-.04.51-.05-.03-.09-.08-.11-.07-.12.03-.17-.06-.23-.12l-.29-.29-.1-.1-.02.01.1.16q.08.09.13.19.06.08.03.2l-.25-.03q-.09-.02-.12.07c-.03.1-.04.1-.15.1l.06.1q.06.12-.03.2l-.18.18a.2.2 0 0 1-.19.05l-.67-.17q-.05-.02-.08-.07l-.08-.13-.14-.2-.01.1.03.38q.02.14-.12.1l-.3-.06c-.07 0-.14-.02-.21.03l.08.21h.24a1 1 0 0 1 .46.25l.24.26h.02l-.01-.04c0-.06-.07-.12.01-.18l.1.1.16.25.09.14.02-.01-.42-.94q.07 0 .1.02l.8.3q.09.06.16-.02l.15-.17q.08-.08.13.01l.04.08.22.44.16.3h.02q-.05-.17-.13-.34c-.06-.18-.17-.35-.21-.55.14.04.36.33.57.74l.05.07.02-.01-.05-.13-.14-.43q-.05-.14.03-.26l.1.05-.02-.2.03-.02.06.06.22.33q.01.03.04.04c-.04-.21-.2-.38-.23-.62l.16.1q-.01-.24.04-.46c.03-.15-.03-.3-.07-.44q.04 0 .06.02l.28.38q.04.02.07.08l.04.07.01-.02-.05-.08-.33-.5q-.31-.44-.49-.51m-6.57.32c0 .16.1.28.07.42l-.36.09c.09.14.03.23-.06.33l-.14.17q-.06.06-.02.13l.16.28q.04.06.13.06h.23c.11 0 .21.02.27.14l.05.05v-.13q.03-.08.08-.11l.26-.03.04.03.07.06c.02-.1-.08-.2-.02-.3l.12.03c-.02-.12-.07-.24-.07-.36q0-.18.12-.36.14.1.23.25.28.39.5.84c.16-.08.26.06.4.08 0-.1-.13-.44-.2-.49a.1.1 0 0 0-.1-.03q-.09.02-.19.07l-.08-.13a4 4 0 0 0-.47-.78l-.23-.26-.39.29q-.08.05-.13-.02l-.17-.2z', '#111']]],
  ['Claude', 142, 149, [['M4.709 15.955l4.72-2.647.08-.23-.08-.128H9.2l-.79-.048-2.698-.073-2.339-.097-2.266-.122-.571-.121L0 11.784l.055-.352.48-.321.686.06 1.52.103 2.278.158 1.652.097 2.449.255h.389l.055-.157-.134-.098-.103-.097-2.358-1.596-2.552-1.688-1.336-.972-.724-.491-.364-.462-.158-1.008.656-.722.881.06.225.061.893.686 1.908 1.476 2.491 1.833.365.304.145-.103.019-.073-.164-.274-1.355-2.446-1.446-2.49-.644-1.032-.17-.619a2.97 2.97 0 01-.104-.729L6.283.134 6.696 0l.996.134.42.364.62 1.414 1.002 2.229 1.555 3.03.456.898.243.832.091.255h.158V9.01l.128-1.706.237-2.095.23-2.695.08-.76.376-.91.747-.492.584.28.48.685-.067.444-.286 1.851-.559 2.903-.364 1.942h.212l.243-.242.985-1.306 1.652-2.064.73-.82.85-.904.547-.431h1.033l.76 1.129-.34 1.166-1.064 1.347-.881 1.142-1.264 1.7-.79 1.36.073.11.188-.02 2.856-.606 1.543-.28 1.841-.315.833.388.091.395-.328.807-1.969.486-2.309.462-3.439.813-.042.03.049.061 1.549.146.662.036h1.622l3.02.225.79.522.474.638-.079.485-1.215.62-1.64-.389-3.829-.91-1.312-.329h-.182v.11l1.093 1.068 2.006 1.81 2.509 2.33.127.578-.322.455-.34-.049-2.205-1.657-.851-.747-1.926-1.62h-.128v.17l.444.649 2.345 3.521.122 1.08-.17.353-.608.213-.668-.122-1.374-1.925-1.415-2.167-1.143-1.943-.14.08-.674 7.254-.316.37-.729.28-.607-.461-.322-.747.322-1.476.389-1.924.315-1.53.286-1.9.17-.632-.012-.042-.14.018-1.434 1.967-2.18 2.945-1.726 1.845-.414.164-.717-.37.067-.662.401-.589 2.388-3.036 1.44-1.882.93-1.086-.006-.158h-.055L4.132 18.56l-1.13.146-.487-.456.061-.746.231-.243 1.908-1.312-.006.006z', '#d97757']]],
  ['Codex', 58, 149, [['M8.086.457a6.105 6.105 0 013.046-.415c1.333.153 2.521.72 3.564 1.7a.117.117 0 00.107.029c1.408-.346 2.762-.224 4.061.366l.063.03.154.076c1.357.703 2.33 1.77 2.918 3.198.278.679.418 1.388.421 2.126a5.655 5.655 0 01-.18 1.631.167.167 0 00.04.155 5.982 5.982 0 011.578 2.891c.385 1.901-.01 3.615-1.183 5.14l-.182.22a6.063 6.063 0 01-2.934 1.851.162.162 0 00-.108.102c-.255.736-.511 1.364-.987 1.992-1.199 1.582-2.962 2.462-4.948 2.451-1.583-.008-2.986-.587-4.21-1.736a.145.145 0 00-.14-.032c-.518.167-1.04.191-1.604.185a5.924 5.924 0 01-2.595-.622 6.058 6.058 0 01-2.146-1.781c-.203-.269-.404-.522-.551-.821a7.74 7.74 0 01-.495-1.283 6.11 6.11 0 01-.017-3.064.166.166 0 00.008-.074.115.115 0 00-.037-.064 5.958 5.958 0 01-1.38-2.202 5.196 5.196 0 01-.333-1.589 6.915 6.915 0 01.188-2.132c.45-1.484 1.309-2.648 2.577-3.493.282-.188.55-.334.802-.438.286-.12.573-.22.861-.304a.129.129 0 00.087-.087A6.016 6.016 0 015.635 2.31C6.315 1.464 7.132.846 8.086.457zm-.804 7.85a.848.848 0 00-1.473.842l1.694 2.965-1.688 2.848a.849.849 0 001.46.864l1.94-3.272a.849.849 0 00.007-.854l-1.94-3.393zm5.446 6.24a.849.849 0 000 1.695h4.848a.849.849 0 000-1.696h-4.848z', '#111']]],
]
// Whoever wears the outlaw's cap has the round. It moves on at each stop, because any agent will do.
function crew() {
  return [...AGENTS.map(([name, x, y, paths], i) => h('g', { class: 'gc-agent', 'data-agent': String(i), transform: 'translate(' + x + ' ' + y + ')' }, h('title', null, name), h('circle', { r: 26 }),
    h('g', { transform: 'translate(-18 -18) scale(1.5)' }, ...paths.map(([d, fill]) => h('path', { d, style: { fill, fillRule: 'evenodd' } }))))),
    h('g', { class: 'gc-cap' }, h('g', { transform: 'rotate(-7) scale(.42) translate(-101 -72)' },
      h('path', { d: 'M112 60c4-16 14-26 28-30c-2 14-10 26-22 34z', style: { fill: '#c8372d' } }),
      h('path', { d: 'M46 76c18-4 28-32 58-36c14 6 24 20 28 32l24 2c-34 10-76 10-110 2z', style: { fill: '#2f8a52', stroke: '#17492b', strokeWidth: '4', strokeLinejoin: 'round' } })))]
}
function scene(d) {
  const state = watch(d), tasks = d.agent
  const stops = tasks ? [...tasks.map(t => t.id), 'human'] : []
  return h('section', { class: 'gc-scene' }, tasks ? h('h2', null, thesis(d)) : null,
    h('div', { class: 'gc-board' + (state.on ? '' : ' gc-asleep') + (tasks ? '' : ' gc-alone') },
      tasks ? h('div', { class: 'gc-stage' },
        h('svg', { class: 'gc-spokes', viewBox: '0 0 100 100', preserveAspectRatio: 'none', 'aria-hidden': 'true' },
          ...stops.map(id => h('line', { class: PLACES[id][2] ? 'gc-in' : null, 'data-task': id, x1: 50, y1: 50, x2: PLACES[id][0], y2: PLACES[id][1] }))),
        ...stops.map(id => h('i', { class: 'gc-post' + (PLACES[id][2] ? ' gc-in' : ''), 'data-task': id, 'aria-hidden': 'true', style: { '--x': PLACES[id][0] + '%', '--y': PLACES[id][1] + '%' } })),
        h('div', { class: 'gc-hub' },
          h('svg', { viewBox: '0 0 200 200', 'aria-hidden': 'true' }, h('circle', { class: 'gc-disc', cx: 100, cy: 100, r: 99 }),
            h('g', { class: 'gc-ticks' }, ...Array.from({ length: 60 }, (_, i) => h('line', { x1: 100, y1: 3, x2: 100, y2: 9, transform: 'rotate(' + i * 6 + ' 100 100)', style: { '--i': String(i) } }))),
            ...crew()),
          h('p', null, h('b', null, 'My Agent'), h('span', { class: 'gc-doing' }))),
        ...tasks.map(t => h('div', { class: 'gc-task', 'data-task': t.id, title: t.note, style: { '--x': PLACES[t.id][0] + '%', '--y': PLACES[t.id][1] + '%' } },
          h('b', null, t.count.toLocaleString()), h('span', null, t.label), h('small', null, t.note)))) : null,
      human(d.jobs)),
    tasks ? h('div', { class: 'gc-foot' }, h('span', null, state.on ? 'Any agent can run this, such as OpenClaw, Hermes, Claude or Codex. The movement shows the round, not live activity.' : 'The figures come from your records.'),
      state.on ? h('button', { type: 'button' }) : null) : null,
    h('details', { class: 'gc-how' }, h('summary', null, 'How the jobs figure is estimated'),
      h('p', null, d.jobs.note),
      d.jobs.lines.length ? h('table', null, h('tbody', null, ...d.jobs.lines.map(l => h('tr', null, h('td', null, l.label), h('td', null, l.count), h('td', null, l.hours + ' h'))))) : null,
      h('p', null, 'One job is ' + d.jobs.hours_per_job.toLocaleString() + ' hours a year. '
        + (d.jobs.survey.answers ? 'At the ' + d.jobs.survey.hours_each + ' hours per request reported in a ' + d.jobs.survey.source + ', the answers alone would be ' + d.jobs.survey.display + ' jobs.'
          : 'For comparison, a ' + d.jobs.survey.source + ', reported ' + d.jobs.survey.hours_each + ' hours per access request.'))))
}
// Walk the round. It only switches classes on what scene() drew, so both pages move alike. Returns a function that stops it.
const DOING = { write: 'writes letters', send: 'sends on your yes', watch: 'watches deadlines', reply: 'logs replies', chase: 'chases late ones', complain: 'files complaints', human: 'puts people to work' }
let paused = matchMedia('(prefers-reduced-motion: reduce)').matches, stopAt = 0
function tour(root, on) {
  const board = root.querySelector('.gc-board'), doing = root.querySelector('.gc-doing'), button = root.querySelector('.gc-foot button'), stops = Object.keys(PLACES)
  let timer
  if (!doing) return () => {}
  function show() {
    clearTimeout(timer)
    const id = stops[stopAt]
    board.classList.toggle('gc-on', on && !paused)
    for (const n of board.querySelectorAll('[data-task]')) n.classList.toggle('gc-now', on && n.dataset.task === id)
    const turn = stopAt % AGENTS.length, [, x, y] = AGENTS[turn]
    for (const n of board.querySelectorAll('[data-agent]')) n.classList.toggle('gc-now', on && n.dataset.agent === String(turn))
    board.style.setProperty('--cap-x', x + 'px')
    board.style.setProperty('--cap-y', y - 22 + 'px')
    doing.textContent = on ? DOING[id] : 'is resting'
    if (button) button.textContent = paused ? 'Play' : 'Pause'
    if (on && !paused) timer = setTimeout(() => { stopAt = (stopAt + 1) % stops.length; show() }, STEP)
  }
  if (button) button.onclick = () => { paused = !paused; show() }
  show()
  return () => clearTimeout(timer)
}

// The route: every letter at the stage it has reached. Its bar fills as the company's time to answer runs out.
const SHOWN = 12     // letters drawn per stage
const FILLS = { waiting: '#2f8a52', you: '#d08a00', late: '#c8372d', closed: 'var(--gc-soft)' }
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
const caption = r => ': ' + r.next + (r.days_left == null || r.stage === 'complaint' ? '' : ', ' + short(r)) + '.'
function route(d) {
  return h('section', { class: 'gc-route' }, h('h2', null, headline(d)), h('div', { class: 'gc-track', style: { '--cols': columns(d) } }, ...d.stages.map(s => {
    const all = lettersAt(d, s)
    return h('div', { class: 'gc-stop' + (s.total ? ' gc-has' : '') }, h('b', null, s.total), h('h3', null, s.label),
      all.length ? h('ul', null, ...all.slice(0, SHOWN).map(r => h('li', { class: 'gc-letter', title: r.company + caption(r), style: { '--fill': FILLS[r.status] } },
        h('strong', null, brief(r)), h('small', null, short(r)), used(r) ? h('i', { style: { width: used(r) * 100 + '%' } }) : null)),
      all.length > SHOWN ? h('li', { class: 'gc-more' }, '+' + (all.length - SHOWN) + ' more below') : null) : null)
  })))
}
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

function Scene({ d }) {
  const root = useRef(null), on = watch(d).on
  useEffect(() => tour(root.current, on), [on, !d.agent])
  return el('div', { ref: root }, scene(d))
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
    el(Scene, { d }),
    charts && d.requests.length ? route(d) : null,
    charts && d.requests.length ? el(Speed, { s: d.speed }) : null,
    charts && d.agent ? null : el('p', { style: { ...soft, marginTop: 24 } }, 'Part of this page needs a newer backend. Update the plugin where Hermes runs, then restart its dashboard process.'),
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
