/**
 * Films the real app doing real work with real models, for the landing page.
 * Sign-in and data come from Google's local test emulators (no real accounts); the model is a real one (Gemini first, Groq as a fallback
 * for the build scene) using the key in the repository secrets. Nothing on screen is scripted but the person's typing and clicking.
 *
 *   firebase emulators:exec --only auth,firestore --project demo-openlobs "node scripts/landing-films.cjs"
 *
 * Output (FILMS_OUT, default films/): project.mp4, specialist.mp4, notes.json (model used, timestamps of key moments), a few screenshots.
 * Chromium's screencast hands over a JPEG every time the page repaints, with a timestamp; those frames are rebuilt into a steady 30 fps file.
 */
const { chromium } = require('playwright-core')
const { spawn, execFileSync } = require('child_process')
const fs = require('fs')

// FILM_LOCAL=1 runs the scenes against an app that is already running on :3000 (the capture rig, no model key, no network) only to check the clicks.
const LOCAL = !!process.env.FILM_LOCAL
const PORT = LOCAL ? 3000 : 3100
const BASE = `http://127.0.0.1:${PORT}`
const AUTH = `http://${process.env.FIREBASE_AUTH_EMULATOR_HOST || '127.0.0.1:9099'}`
const OUT = process.env.FILMS_OUT || 'films'
const TMP = process.env.RUNNER_TEMP ? `${process.env.RUNNER_TEMP}/film` : '/tmp/film'
const W = 1440, H = 900, DPR = 1.25
const ONLY = (process.env.FILM_SCENES || 'automation,reef').split(',')
const MODELS = (process.env.LIVE_MODELS || 'google/gemini-3.8-flash,google/gemini-3.5-flash,google/gemini-3.1-flash-lite,groq/gpt-oss-120b,groq/gpt-oss-20b,groq/qwen3.8-27b').split(',')
const KEYS = { google: 'GEMINI_API_KEY', groq: 'GROQ_API_KEY' }
const usable = LOCAL ? ['google/gemini-3.5-flash'] : MODELS.filter(m => process.env[KEYS[m.split('/')[0]]]).sort((a, b) => (b === 'google/gemini-3.5-flash') - (a === 'google/gemini-3.5-flash'))
fs.mkdirSync(OUT, { recursive: true }); fs.mkdirSync(TMP, { recursive: true })
const sleep = ms => new Promise(r => setTimeout(r, ms))
const ease = t => (t < 0.5 ? 4 * t * t * t : 1 - Math.pow(-2 * t + 2, 3) / 2)
const redact = t => String(t).replace(/AIza[0-9A-Za-z_-]{20,}/g, '[key]').replace(/gsk_[0-9A-Za-z]{20,}/g, '[key]')
const notes = { scenes: {}, log: [] }
const note = m => { notes.log.push(redact(m)); console.log(redact(m)) }
const save = () => fs.writeFileSync(`${OUT}/notes.json`, JSON.stringify(notes, null, 1))

// The Reef moderator is a made-up account in the sign-in emulator; it is the only one allowed to press "Publish or update" on the official agents.
const ADMIN_EMAIL = 'moderator@example.com'
const server = LOCAL ? null : spawn('npx', ['vite', '--host', '127.0.0.1', '--port', String(PORT), '--strictPort'], {
  env: { ...process.env, GOOGLE_CLOUD_PROJECT: 'demo-openlobs', NODE_ENV: 'development', REEF_ADMINS: ADMIN_EMAIL, VITE_AUTH_EMULATOR_URL: AUTH, VITE_FIRESTORE_EMULATOR_HOST: process.env.FIRESTORE_EMULATOR_HOST || '127.0.0.1:8080' },
  stdio: ['ignore', 'pipe', 'pipe'], detached: true
})
let serverLog = ''
if (server) for (const s of [server.stdout, server.stderr]) s.on('data', d => { serverLog += d.toString(); if (serverLog.length > 300_000) serverLog = serverLog.slice(-150_000) })
const stopServer = () => { if (server) try { process.kill(-server.pid) } catch {} }
process.on('exit', stopServer)
async function waitForApp() { for (let i = 0; i < 150; i++) { try { const r = await fetch(`${BASE}/api/health`); if (r.status < 500) return true } catch {} await sleep(1000) } return false }

let token
const api = (p, init = {}) => fetch(`${BASE}${p}`, { ...init, headers: { Authorization: `Bearer ${token}`, 'Content-Type': 'application/json', Accept: 'application/json', ...(init.headers || {}) } })
const EMAIL = `ama-${Date.now()}@example.com`, PASSWORD = 'film-password-123'

/** A tiny real request to see whether a model has room right now. */
async function hasRoom(m) {
  if (LOCAL) return true
  const created = await api('/api/chats', { method: 'POST', body: JSON.stringify({ input: 'ping' }) })
  const chat = await created.json()
  const res = await api(`/api/chats/${chat.id}`, { method: 'POST', headers: { Accept: 'text/event-stream' }, body: JSON.stringify({ model: m, messages: [{ id: 'u1', role: 'user', parts: [{ type: 'text', text: 'Reply with the single word: pong' }] }] }) })
  const raw = await res.text()
  return res.status === 200 && /pong/i.test(raw) && !/"type":"error"/.test(raw)
}
/** The sidebar of a recording should only hold what the viewer is shown: remove the probe and failed-attempt chats. */
async function clearChats() {
  try {
    const r = await api('/api/chats'); const list = await r.json()
    for (const c of Array.isArray(list) ? list : []) await api(`/api/chats/${c.id}`, { method: 'DELETE' }).catch(() => {})
  } catch {}
}
const gone = new Set()
async function pickModel(onlyProvider) {
  for (const m of usable) {
    if (gone.has(m) || (onlyProvider && !m.startsWith(onlyProvider + '/'))) continue
    if (await hasRoom(m).catch(() => false)) return m
    note(`  ${m} has no room right now, next`); gone.add(m)
  }
  return null
}

const CURSOR = `
(() => {
  const mk = () => {
    if (document.getElementById('__cur') || !document.documentElement) return
    const c = document.createElement('div'); c.id = '__cur'
    c.style.cssText = 'position:fixed;left:0;top:0;width:28px;height:28px;z-index:2147483647;pointer-events:none;transform:translate(-100px,-100px);filter:drop-shadow(0 2px 3px rgba(0,0,0,.35))'
    c.innerHTML = '<svg width="28" height="28" viewBox="0 0 28 28"><path d="M5 3l16 9.5-7 1.8-3.6 6.4z" fill="#fff" stroke="#000" stroke-width="1.6" stroke-linejoin="round"/></svg>'
    document.documentElement.appendChild(c)
    const r = document.createElement('div'); r.id = '__rip'
    r.style.cssText = 'position:fixed;left:0;top:0;width:44px;height:44px;margin:-22px 0 0 -22px;border-radius:50%;border:3px solid rgba(0,153,255,.95);z-index:2147483646;pointer-events:none;opacity:0;transform:scale(.3)'
    document.documentElement.appendChild(r)
    addEventListener('mousemove', e => { c.style.transform = 'translate(' + e.clientX + 'px,' + e.clientY + 'px)' }, true)
    addEventListener('mousedown', e => { r.style.left = e.clientX + 'px'; r.style.top = e.clientY + 'px'; r.animate([{ opacity: .9, transform: 'scale(.3)' }, { opacity: 0, transform: 'scale(1.3)' }], { duration: 520, easing: 'ease-out' }) }, true)
  }
  try { mk() } catch (e) {}
  document.addEventListener('DOMContentLoaded', () => { try { mk() } catch (e) {} })
})()`

let current = null
/** When something goes wrong on the runner nobody is watching: keep a picture, the address, the words on screen and what the API says. */
async function diag(tag) {
  const f = current; if (!f || !f.page) return
  try {
    await f.page.screenshot({ path: `${OUT}/${tag}-failed.png` })
    const text = await f.page.evaluate(() => document.body.innerText).catch(() => '')
    note(`[${tag}] url=${f.page.url()} text=${JSON.stringify(redact(text).slice(0, 900))}`)
    const wl = await api('/api/workflows').then(async r => `${r.status} ${(await r.text()).slice(0, 400)}`).catch(e => String(e.message))
    note(`[${tag}] GET /api/workflows -> ${redact(wl)}`)
  } catch (e) { note(`[${tag}] diag failed: ${String(e.message).slice(0, 100)}`) }
  await f.ctx?.close().catch(() => {})
}
class Film {
  constructor(name) { this.name = name; this.dir = `${TMP}/${name}`; this.frames = []; this.mx = 800; this.my = 450; this.marks = {} }
  async open(browser, model, startPath = '/') {
    fs.rmSync(this.dir, { recursive: true, force: true }); fs.mkdirSync(this.dir, { recursive: true })
    this.ctx = await browser.newContext({ viewport: { width: W, height: H }, deviceScaleFactor: DPR, colorScheme: 'dark', reducedMotion: 'no-preference' })
    await this.ctx.addInitScript(CURSOR)
    await this.ctx.addInitScript(m => { try { localStorage.setItem('model', m) } catch {} }, model)
    this.page = await this.ctx.newPage(); current = this
    this.page.on('pageerror', e => note(`page error: ${redact(e.message).slice(0, 200)}`))
    await this.page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 120_000 })
    await sleep(LOCAL ? 3000 : 6000)
    // Sign in before the camera rolls.
    const signIn = async () => {
      await this.page.getByRole('button', { name: /sign in|log in|get started/i }).first().click({ timeout: 30_000 })
      await sleep(1500)
      await this.page.getByPlaceholder('name@example.com').fill(EMAIL)
      await this.page.getByPlaceholder('••••••••').fill(PASSWORD)
      await this.page.getByRole('button', { name: /^sign in$/i }).last().click()
    }
    this.signIn = signIn
    if (!LOCAL) await signIn()
    await this.page.getByText(/Good (morning|afternoon|evening)/).first().waitFor({ timeout: 60_000 }).catch(() => note('  (did not see the greeting)'))
    // Open the page the scene starts on before the camera rolls (the signed-in state is kept by the browser).
    if (startPath !== '/') { await this.page.goto(BASE + startPath, { waitUntil: 'domcontentloaded', timeout: 120_000 }); await sleep(LOCAL ? 6000 : 4000) }
    // The browser sometimes comes back from a page change signed out (the dev server re-bundling reloads it): sign in again, off camera.
    for (let k = 0; k < 2 && !LOCAL; k++) {
      const out = /\bSign in\b/.test(await this.page.evaluate(() => document.body.innerText).catch(() => ''))
      if (!out) break
      note(`  (signed out after opening ${startPath}, signing in again)`)
      await this.page.goto(BASE, { waitUntil: 'domcontentloaded', timeout: 120_000 }); await sleep(4000)
      if (/\bSign in\b/.test(await this.page.evaluate(() => document.body.innerText).catch(() => ''))) { await signIn().catch(e => note(`  sign-in: ${String(e.message).slice(0, 80)}`)); await this.page.getByText(/Good (morning|afternoon|evening)/).first().waitFor({ timeout: 40_000 }).catch(() => {}) }
      await this.page.goto(BASE + startPath, { waitUntil: 'domcontentloaded', timeout: 120_000 }); await sleep(5000)
    }
    await this.page.mouse.move(this.mx, this.my)
    await sleep(1200)
    return this.page
  }
  async start() {
    this.cdp = await this.ctx.newCDPSession(this.page)
    this.t0 = null
    this.cdp.on('Page.screencastFrame', async ev => {
      const t = ev.metadata.timestamp
      if (this.t0 == null) this.t0 = t
      const f = `${this.dir}/f${String(this.frames.length).padStart(6, '0')}.jpg`
      fs.writeFileSync(f, Buffer.from(ev.data, 'base64'))
      this.frames.push({ f, t: t - this.t0 })
      this.cdp.send('Page.screencastFrameAck', { sessionId: ev.sessionId }).catch(() => {})
    })
    await this.cdp.send('Page.startScreencast', { format: 'jpeg', quality: 90, maxWidth: Math.round(W * DPR), maxHeight: Math.round(H * DPR), everyNthFrame: 1 })
    this.wall = Date.now()
    await sleep(250)
  }
  mark(label) { const s = +((Date.now() - this.wall) / 1000).toFixed(2); this.marks[label] = s; note(`  [${this.name}] ${label} at ${s}s`); return s }
  async glide(x, y, ms = 650) {
    const sx = this.mx, sy = this.my, n = Math.max(6, Math.round(ms / 16))
    for (let i = 1; i <= n; i++) { const e = ease(i / n); await this.page.mouse.move(sx + (x - sx) * e, sy + (y - sy) * e); await sleep(ms / n) }
    this.mx = x; this.my = y
  }
  async over(locator, ms = 650, dx = 0.5, dy = 0.5) {
    const el = locator.first()
    await el.scrollIntoViewIfNeeded().catch(() => {})
    const b = await el.boundingBox()
    if (!b) throw new Error('no box for target')
    await this.glide(b.x + b.width * dx, b.y + b.height * dy, ms)
  }
  async click(locator, ms = 650) { await this.over(locator, ms); await sleep(120); await this.page.mouse.down(); await sleep(70); await this.page.mouse.up(); await sleep(150) }
  async type(text, perChar = 34) { for (const ch of text) { await this.page.keyboard.type(ch); await sleep(perChar + Math.random() * 22) } }
  async wheel(total, steps = 18, gap = 40) { for (let i = 0; i < steps; i++) { await this.page.mouse.wheel(0, total / steps); await sleep(gap) } }
  /** Zooms a canvas the way a person does: the wheel, with the pointer over the spot to zoom into. */
  async zoomAt(x, y, total, steps = 14, gap = 45) { await this.glide(x, y, 600); for (let i = 0; i < steps; i++) { await this.page.mouse.wheel(0, total / steps); await sleep(gap) } }
  /** Pans a canvas by dragging empty space. */
  async drag(x1, y1, x2, y2, ms = 900) { await this.glide(x1, y1, 500); await this.page.mouse.down(); await this.glide(x2, y2, ms); await this.page.mouse.up(); await sleep(250) }
  async shot(name) { try { await this.page.screenshot({ path: `${OUT}/${this.name}-${name}.png` }) } catch {} }
  /** Waits until the page text has stopped changing for `quiet` seconds (the answer has finished streaming). */
  async settle(maxS = 300, quiet = 12) {
    const start = Date.now(); let last = -1, still = 0
    await sleep(5000)
    while ((Date.now() - start) / 1000 < maxS) {
      await sleep(2000)
      const len = await this.page.evaluate(() => document.body.innerText.length).catch(() => last)
      still = len === last ? still + 2 : 0; last = len
      if (still >= quiet) return true
    }
    return false
  }
  async stop(keep = true) {
    await sleep(300)
    await this.cdp.send('Page.stopScreencast').catch(() => {})
    await this.ctx.close()
    const fr = this.frames
    if (!keep) { notes.scenes[this.name + '-discarded'] = { frames: fr.length }; return }
    if (fr.length < 2) throw new Error('no frames for ' + this.name)
    const list = fr.map((x, i) => `file '${x.f}'\nduration ${Math.max(0.001, (fr[i + 1] ? fr[i + 1].t - x.t : 0.25)).toFixed(4)}`).join('\n') + `\nfile '${fr[fr.length - 1].f}'\n`
    fs.writeFileSync(`${this.dir}/list.txt`, list)
    execFileSync('ffmpeg', ['-y', '-loglevel', 'error', '-f', 'concat', '-safe', '0', '-i', `${this.dir}/list.txt`, '-vf', `fps=30,scale=${2 * Math.round(W * DPR / 2)}:${2 * Math.round(H * DPR / 2)}:flags=lanczos,format=yuv420p`, '-c:v', 'libx264', '-preset', 'veryfast', '-crf', '21', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', `${OUT}/${this.name}.mp4`])
    const dur = fr[fr.length - 1].t
    note(`  ${this.name}: ${fr.length} frames over ${dur.toFixed(1)} s`)
    fs.rmSync(this.dir, { recursive: true, force: true })
    return dur
  }
}

const PROJECT_PROMPT = "Design a premium website for Akosua's Bakery in Osu, Accra, the quality of a top design studio. A dark, rich hero in deep crust-brown and gold with a huge serif headline \"Bread that tastes like home.\" beside a large, detailed, glowing loaf drawn in inline SVG. Then a menu of six breads and pastries as cards, each with its own SVG artwork and GHS price, the bakery's story, opening hours, and a working \"Order for tomorrow\" basket that adds up the total. Smooth hover and scroll effects, great on phones. Load nothing from the internet: no image links, no web fonts. Make it a project: index.html with inline CSS and JS, plus a short README.md."
const SPECIALIST_PROMPTS = [
  'This is a research job. Use your researcher agent Chameleon. It has to search the web and read each app’s own pricing page before it answers. Compare the three best invoicing apps for a small shop in Ghana, give each price with its link, and tell me which is cheapest.',
  'Use your researcher agent Chameleon for this. It must search the web for each app’s pricing page first. Which invoicing app is cheapest for a small shop in Ghana? Name three and give each price with its link.'
]

async function projectScene(browser) {
  let good = 0
  for (let attempt = 0; attempt < 5 && good < 3; attempt++) {
    const m = await pickModel()
    if (!m) { note('[project] no model had room'); return false }
    note(`[project] attempt ${attempt + 1} with ${m}`)
    await clearChats(); const f = new Film('project-' + (good + 1)); const page = await f.open(browser, m)
    await f.start(); await sleep(1200)
    f.mark('start')
    await f.click(page.locator('textarea').first(), 800)
    await f.type(PROJECT_PROMPT, 30)
    await sleep(500); await page.keyboard.press('Enter'); f.mark('sent')
    let paneAt = null
    const t0 = Date.now()
    while ((Date.now() - t0) / 1000 < 90 && paneAt == null) { await sleep(1000); if (await page.getByRole('tab', { name: 'Preview' }).first().isVisible().catch(() => false)) paneAt = f.mark('pane-open') }
    const done = await f.settle(300, 14)
    f.mark('answer-done')
    const text = await page.evaluate(() => document.body.innerText)
    const created = (text.match(/Created/g) || []).length
    note(`[project] settled=${done} created=${created}`)
    if (created < 2 || /free allowance|rate limit|busy right now|reached its/i.test(text.slice(-1500))) { note(`[project] ${m} did not finish a project, next`); gone.add(m); await f.stop(false); continue }
    await sleep(1500)
    let previewOk = false
    try {
      await f.click(page.getByRole('tab', { name: 'Preview' }), 800); f.mark('preview'); await sleep(3000)
      await f.shot('preview')
      const pv = await page.evaluate(() => document.body.innerText)
      previewOk = !/preview cannot show/i.test(pv)
      note(`[project] preview shows the page: ${previewOk}`)
      const html = page.frameLocator('iframe[title^="Preview of"]').locator('html')
      await html.evaluate(async el => { const w = el.ownerDocument.defaultView; const max = el.scrollHeight - w.innerHeight; const t0 = performance.now(); await new Promise(res => { const step = () => { const p = Math.min(1, (performance.now() - t0) / 3500); w.scrollTo(0, max * (p < .5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2)); p < 1 ? requestAnimationFrame(step) : res() }; step() }) }).catch(() => {})
      await sleep(1200)
      await html.evaluate(el => el.ownerDocument.defaultView.scrollTo({ top: 0, behavior: 'smooth' })).catch(() => {})
      await sleep(1400)
    } catch (e) { note(`[project] preview: ${redact(e.message).slice(0, 140)}`) }
    if (!previewOk) { note(`[project] ${m} built a page the preview cannot show, next`); await f.stop(false); continue }
    try { fs.writeFileSync(`${OUT}/site-${good + 1}.html`, await page.frameLocator('iframe[title^="Preview of"]').locator('html').evaluate(el => '<!doctype html>\n' + el.outerHTML)) } catch (e) { note(`[project] could not save the page: ${redact(e.message).slice(0, 100)}`) }
    try { await f.click(page.getByRole('tab', { name: /^Code$/ }), 700); f.mark('code'); await sleep(2600); await f.shot('code') } catch (e) { note(`[project] code tab: ${redact(e.message).slice(0, 100)}`) }
    try { await f.click(page.getByRole('tab', { name: 'Preview' }), 700); await sleep(2200) } catch {}
    f.mark('end')
    const dur = await f.stop()
    good++
    notes.scenes['project-' + good] = { model: m, seconds: dur, marks: f.marks, filesCreated: created }
    save()
  }
  return good > 0
}

async function specialistScene(browser) {
  for (let attempt = 0; attempt < 4; attempt++) {
    const m = await pickModel('google')
    if (!m) { note('[specialist] no Gemini model had room (small free plans are not offered specialists)'); return false }
    const prompt = SPECIALIST_PROMPTS[Math.min(attempt, 1)]
    note(`[specialist] attempt ${attempt + 1} with ${m}`)
    await clearChats(); const f = new Film('specialist'); const page = await f.open(browser, m)
    await f.start(); await sleep(1200)
    f.mark('start')
    await f.click(page.locator('textarea').first(), 800)
    await f.type(prompt, 28)
    await sleep(500); await page.keyboard.press('Enter'); f.mark('sent')
    const t0 = Date.now(); let handedAt = null
    while ((Date.now() - t0) / 1000 < 120 && handedAt == null) { await sleep(1500); if (/Chameleon/i.test(await page.evaluate(() => document.body.innerText).catch(() => ''))) handedAt = f.mark('handed-to-chameleon') }
    const done = await f.settle(300, 14)
    f.mark('answer-done')
    const text = await page.evaluate(() => document.body.innerText)
    const handed = /Chameleon/i.test(text)
    note(`[specialist] settled=${done} handed=${handed}`)
    if (!handed || /free allowance|rate limit|busy right now|reached its/i.test(text.slice(-1500))) { note(`[specialist] ${m} did not hand over (or hit a limit), trying again`); if (!handed && attempt >= 1) gone.add(m); await f.stop(false); continue }
    await sleep(1200)
    // Open the specialist's steps so the work is visible, then show the answer.
    let searchedOk = false
    try {
      await f.shot('closed')
      const rows = page.locator('button[aria-expanded="false"]'); let opened = 0
      for (let i = 0; i < await rows.count() && opened < 3; i++) {
        const b = await rows.nth(i).boundingBox().catch(() => null)
        if (!b || b.x < 260 || b.x > 900 || b.y < 60 || b.y > 840) continue
        await f.click(rows.nth(i), 700).catch(() => {}); opened++; await sleep(1400)
      }
      f.mark('steps-open'); await f.shot('open')
      // A recording is only kept if the specialist really searched: the trace must show a finished web search, not a failed or skipped one.
      const seen = await page.evaluate(() => document.body.innerText)
      searchedOk = /Searched the web/i.test(seen) && !/Web search unavailable/i.test(seen)
      note(`[specialist] searched=${searchedOk}`)
      await sleep(1800); await f.wheel(900, 24, 45); await sleep(2600)
    } catch (e) { note(`[specialist] steps: ${redact(e.message).slice(0, 140)}`) }
    if (!searchedOk) { note(`[specialist] ${m} did not search the web, trying again`); await f.stop(false); continue }
    f.mark('end')
    const dur = await f.stop()
    notes.scenes.specialist = { model: m, seconds: dur, marks: f.marks, attempt: attempt + 1, prompt }
    fs.writeFileSync(`${OUT}/specialist-text.txt`, redact(text).slice(0, 8000))
    return true
  }
  return false
}


// ---------------------------------------------------------------------------------------------------------------------
// Automations: a workflow that reads real public data, has the model write the note, waits for the person's approval, then posts it.
// ---------------------------------------------------------------------------------------------------------------------
const { morningBrief, RATES_URL, FORECAST_URL } = require('./film-workflow.cjs')

async function clearWorkflows() {
  try { const list = await (await api('/api/workflows')).json(); for (const w of Array.isArray(list) ? list : []) await api(`/api/workflows/${w.id}`, { method: 'DELETE' }).catch(() => {}) } catch {}
}
/** The two public data services the workflow reads, and a test address it can post to, are asked once from this machine before filming. */
async function preflightData() {
  const report = {}; let ok = true
  const ask = async (name, url, init, check) => {
    try {
      const r = await fetch(url, { ...init, signal: AbortSignal.timeout(20_000) }); const t = await r.text()
      let good = r.status === 200; try { if (good && check) good = !!check(JSON.parse(t)) } catch { good = false }
      report[name] = { status: r.status, good, sample: t.slice(0, 140) }; return good
    } catch (e) { report[name] = { error: String(e.message).slice(0, 100) }; return false }
  }
  if (LOCAL) return { ok: true, echo: 'https://postman-echo.com/post', report: { local: true } }
  ok = (await ask('rates', RATES_URL('USD'), {}, j => typeof j.rates?.GHS === 'number')) && ok
  ok = (await ask('forecast', FORECAST_URL, {}, j => typeof j.daily?.precipitation_probability_max?.[0] === 'number')) && ok
  let echo = null
  for (const u of ['https://postman-echo.com/post', 'https://httpbin.org/post']) { if (await ask('echo ' + new URL(u).host, u, { method: 'POST', headers: { 'Content-Type': 'text/plain' }, body: 'check' })) { echo = u; break } }
  note(`[automation] preflight: ${JSON.stringify(report)}`)
  return { ok: ok && !!echo, echo: echo || 'https://postman-echo.com/post', report }
}
const waitText = async (page, re, secs) => { const t0 = Date.now(); while ((Date.now() - t0) / 1000 < secs) { if (re.test(await page.evaluate(() => document.body.innerText).catch(() => ''))) return true; await sleep(700) } return false }

const canvasPoint = async (page, fx, fy) => { const b = await page.locator('.vue-flow').first().boundingBox(); return [b.x + b.width * fx, b.y + b.height * fy] }
/** Drags the empty canvas until the step with this text sits at (fx, fy) of the canvas. */
async function bringTo(f, page, text, fx, fy, ms = 1100) {
  const b = await page.locator('.vue-flow').first().boundingBox()
  const nb = await page.locator('.vue-flow__node').filter({ hasText: text }).first().boundingBox()
  let dx = b.x + b.width * fx - (nb.x + nb.width / 2), dy = b.y + b.height * fy - (nb.y + nb.height / 2)
  const lim = b.width * 0.8; dx = Math.max(-lim, Math.min(lim, dx))
  const sx = dx > 0 ? b.x + b.width * 0.08 : b.x + b.width * 0.92, sy = b.y + b.height * 0.2
  await f.drag(sx, sy, sx + dx, sy + dy, ms)
}

/** Scrolls the scrollable part of the open dialog (the test-run log) to the bottom or the top, eased, over `ms`. */
async function dialogScroll(page, to, ms) {
  const ok = await page.evaluate(async ({ to, ms }) => {
    const d = [...document.querySelectorAll('[role=dialog]')].pop(); if (!d) return false
    const el = [d, ...d.querySelectorAll('*')].find(e => { const o = getComputedStyle(e).overflowY; return (o === 'auto' || o === 'scroll') && e.scrollHeight > e.clientHeight + 40 })
    if (!el) return false
    const from = el.scrollTop, target = to === 'bottom' ? el.scrollHeight - el.clientHeight : 0, t0 = performance.now()
    await new Promise(res => { const step = () => { const p = Math.min(1, (performance.now() - t0) / ms); el.scrollTop = from + (target - from) * (p < .5 ? 2 * p * p : 1 - Math.pow(-2 * p + 2, 2) / 2); p < 1 ? requestAnimationFrame(step) : res() }; step() })
    return true
  }, { to, ms })
  if (!ok) throw new Error('no scrollable dialog')
}
/** The first time the browser asks for a page, the dev server may bundle new dependencies and reload it. Do that once, off camera. */
async function prewarm(browser) {
  const f = new Film('warm')
  try {
    const def = morningBrief({ model: 'google/gemini-3.5-flash', echoUrl: 'https://postman-echo.com/post', offline: true })
    const made = await (await api('/api/workflows', { method: 'POST', body: JSON.stringify(def) })).json()
    const page = await f.open(browser, 'google/gemini-3.5-flash', '/workflows')
    for (const path of [`/workflows/${made.id}`, '/reef', '/reef/projects', '/reef/openlobs/deck-builder', '/agents', '/tasks', '/']) {
      await page.goto(BASE + path, { waitUntil: 'domcontentloaded', timeout: 120_000 }).catch(() => {}); await sleep(LOCAL ? 1500 : 6000)
    }
    note('[warm] pages visited once off camera')
  } catch (e) { note(`[warm] ${redact(e.message).slice(0, 160)}`) }
  await f.ctx?.close().catch(() => {})
  await clearWorkflows().catch(() => {})
}
async function automationScene(browser) {
  const pre = await preflightData(); notes.preflight = pre.report
  if (!pre.ok) { note('[automation] a data service did not answer, nothing was filmed'); return false }
  for (let attempt = 0; attempt < 3; attempt++) {
    const m = await pickModel('google')
    if (!m) { note('[automation] no Gemini model had room'); return false }
    note(`[automation] attempt ${attempt + 1} with ${m}`)
    await clearChats(); await clearWorkflows()
    const def = morningBrief({ model: m, echoUrl: pre.echo, offline: LOCAL })
    const made = await (await api('/api/workflows', { method: 'POST', body: JSON.stringify(def) })).json()
    if (!made.id) { note('[automation] the workflow was not saved'); return false }
    const f = new Film('automation'); const page = await f.open(browser, m, '/workflows')
    const seen = await page.getByLabel(`Open ${def.title}`).first().waitFor({ timeout: 25_000 }).then(() => true).catch(() => false)
    if (!seen) { note('[automation] the list did not show the workflow yet, reloading it off camera'); await page.reload({ waitUntil: 'domcontentloaded' }); await sleep(6000) }
    await f.start(); await sleep(1500)
    f.mark('start')
    // The list, then the workflow.
    await f.click(page.getByLabel(`Open ${def.title}`), 900); f.mark('opened')
    await page.locator('.vue-flow__node').first().waitFor({ timeout: 40_000 }); await sleep(1600)
    await f.shot('opened')
    // Clear the node library out of the way, let the app lay the steps out, and fit the whole flow on screen.
    await f.click(page.getByRole('button', { name: 'Toggle node library' }).first(), 700); await sleep(700)
    await f.click(page.getByRole('button', { name: 'Tidy layout' }).first(), 700); await sleep(1500)
    await f.click(page.locator('.vue-flow__controls-fitview').first(), 600); await sleep(1800)
    f.mark('canvas'); await f.shot('canvas')
    // Move in on the flow like a person would: zoom with the wheel, drag the canvas to bring a step to the middle.
    await f.zoomAt(...(await canvasPoint(page, .3, .5)), -1100, 18); await sleep(800)
    await bringTo(f, page, 'Every morning', .26, .5, 1000); await sleep(1500); f.mark('zoomed'); await f.shot('zoomed')
    await bringTo(f, page, 'Pick out the numbers', .5, .5, 1700); await sleep(1100); f.mark('panned'); await f.shot('panned')
    // Open one step to show what it is made of: the formulas that pick the numbers out of the data.
    await f.click(page.locator('.vue-flow__node').filter({ hasText: 'Pick out the numbers' }).first(), 900); await sleep(2800); f.mark('numbers-config'); await f.shot('numbers-config')
    await f.click(page.getByRole('button', { name: 'Close panel' }).first(), 600); await sleep(900)
    await f.click(page.locator('.vue-flow__controls-fitview').first(), 600); await sleep(1700)
    // Run it by hand: the test payload, then Run.
    await f.click(page.getByRole('button', { name: 'Test Run' }).first(), 800); await sleep(1400)
    f.mark('payload')
    await f.click(page.getByRole('button', { name: /^Run$/ }).first(), 700); f.mark('run-started')
    const paused = await waitText(page, /Waiting for your approval/i, 150)
    f.mark('paused'); await f.shot('paused')
    const text = await page.evaluate(() => document.body.innerText)
    note(`[automation] paused=${paused} failed=${/Run failed/i.test(text)}`)
    if (!paused || /Run failed/i.test(text)) {
      note(`[automation] ${m} did not reach the approval step, trying again`)
      try {
        const dlg = await page.locator('[role=dialog]').last().evaluate(el => { const sc = el.querySelector('.overflow-y-auto'); if (sc) sc.scrollTop = 1e6; return el.innerText }).catch(() => '')
        const lines = redact(dlg).split('\n').map(l => l.trim()).filter(Boolean)
        note(`[automation] test run lines about trouble: ${JSON.stringify(lines.filter(l => /error|fail|quota|limit|timed|invalid|not found|denied|rejected/i.test(l)).slice(0, 14))}`)
        note(`[automation] test run, last lines: ${JSON.stringify(lines.slice(-30).join(' | ').slice(-1500))}`)
        await page.screenshot({ path: `${OUT}/automation-run-failed-${attempt + 1}.png` })
      } catch {}
      gone.add(m); await f.stop(false); continue
    }
    await sleep(2200)
    // Look through what each step did, then approve.
    // Look through what each step did: scroll the log the way a person reads it, then back to the approval card.
    try {
      await dialogScroll(page, 'bottom', 6200); await sleep(1100)
      await dialogScroll(page, 'top', 2200); await sleep(900)
    } catch (e) { note(`[automation] log scroll: ${redact(e.message).slice(0, 100)}`) }
    f.mark('looked')
    await f.click(page.getByPlaceholder('Add a comment (optional)').first(), 700); await f.type('Looks right. Post it.', 40); await sleep(500)
    await f.click(page.getByRole('button', { name: 'Approve' }).first(), 700); f.mark('approved')
    const finished = await waitText(page, /Approved\. The workflow continued/i, 90)
    await sleep(2500)
    const after = await page.evaluate(() => document.body.innerText)
    const completed = /Run completed/i.test(after)
    note(`[automation] finished=${finished} completed=${completed}`)
    await f.shot('done')
    if (!finished || !completed) { note(`[automation] the run did not complete after approval, trying again`); await f.stop(false); continue }
    // Scroll the finished log to the last step (the post and its answer).
    try { await dialogScroll(page, 'bottom', 2600); await sleep(1800); await f.shot('post-step') } catch (e) { note(`[automation] post scroll: ${redact(e.message).slice(0, 100)}`) }
    f.mark('post-seen')
    await f.click(page.getByRole('button', { name: 'Close' }).first(), 700); await sleep(1200)
    // Back on the canvas every step shows how it went: look along it, from the branch to the last step.
    await f.zoomAt(...(await canvasPoint(page, .5, .5)), -1000, 18); await sleep(700)
    await bringTo(f, page, 'Rain likely today?', .3, .5, 1200); await sleep(1500); f.mark('canvas-after'); await f.shot('canvas-after')
    await bringTo(f, page, 'Post to the team', .62, .5, 2600); await sleep(1400); f.mark('canvas-end'); await f.shot('canvas-end')
    await f.click(page.locator('.vue-flow__controls-fitview').first(), 600); await sleep(1200)
    // Put it live on its schedule, then look at the history (once the notice has gone).
    await f.click(page.getByRole('button', { name: 'Deploy' }).first(), 800); await sleep(2600); f.mark('deployed'); await f.shot('deployed')
    await sleep(3200)
    await f.click(page.getByRole('button', { name: 'History' }).first(), 700); await page.getByText('Execution history').first().waitFor({ timeout: 15_000 }).catch(() => {}); await sleep(1500); await page.getByText(/Test run|Run completed|success|Completed/i).first().waitFor({ timeout: 8_000 }).catch(() => {}); await sleep(2600); f.mark('history'); await f.shot('history')
    f.mark('end')
    const dur = await f.stop()
    notes.scenes.automation = { model: m, seconds: dur, marks: f.marks, attempt: attempt + 1, echo: pre.echo }
    return true
  }
  return false
}


// ---------------------------------------------------------------------------------------------------------------------
// The Reef: find an official agent, add it with its permissions shown, use it for real work, then share one back (and meet the safety scan).
// ---------------------------------------------------------------------------------------------------------------------
const DECK_PROMPT = "Make a 6-slide deck for Akosua's Bakery to show our bank, asking for a GH₵60,000 loan to buy a second oven. Facts to use, and nothing else: we opened a second shop in Labone in September; weekly orders grew from 120 to 190 since January; the average order is GH₵85; sugar bread is our best seller; the oven would double what we can bake; we can repay GH₵2,750 a month for 24 months. Go straight to the file."
const apiAs = (tok, p, init = {}) => fetch(`${BASE}${p}`, { ...init, headers: { Authorization: `Bearer ${tok}`, 'Content-Type': 'application/json', Accept: 'application/json', ...(init.headers || {}) } })
async function signUp(email, name) {
  const r = await fetch(`${AUTH}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=demo`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email, password: PASSWORD, returnSecureToken: true, displayName: name }) })
  return (await r.json()).idToken
}
/** The sample community. The 14 official agents are the real ones that ship with OpenLobs; the people, posts and the question are made up for this recording. */
async function seedReef() {
  if (LOCAL) return true
  const out = { official: null, people: [] }
  const mod = await signUp(ADMIN_EMAIL, 'Moderator')
  const seeded = await apiAs(mod, '/api/reef/admin/seed', { method: 'POST', body: '{}' })
  out.official = { status: seeded.status, sample: (await seeded.text()).slice(0, 200) }
  if (seeded.status !== 200) { note(`[reef] the official agents were not published: ${JSON.stringify(out.official)}`); notes.reefSeed = out; return false }
  const people = [
    ['efua', 'Efua Tetteh', 'Bookkeeper. I keep small shops in Kumasi tidy.', 'Kumasi, Ghana'],
    ['yaw_o', 'Yaw Owusu', 'Print shop owner. Always looking for a faster way to quote.', 'Takoradi, Ghana'],
    ['kwesi', 'Kwesi Mensah', 'Freelance developer. I fork things and tune them.', 'Accra, Ghana']
  ]
  const tok = {}
  for (const [h, n, bio, place] of people) {
    tok[h] = await signUp(`${h}@example.com`, n)
    const r = await apiAs(tok[h], '/api/reef/profile', { method: 'POST', body: JSON.stringify({ handle: h, name: n, bio, place }) })
    out.people.push([h, r.status])
  }
  const me = await api('/api/reef/profile', { method: 'POST', body: JSON.stringify({ handle: 'ama', name: 'Ama Boateng', bio: 'I run a bakery in Osu, Accra.', place: 'Accra, Ghana' }) })
  out.me = me.status
  const stars = { efua: ['ghana-books-and-tax', 'research-analyst', 'deck-builder', 'writing-desk'], yaw_o: ['deck-builder', 'data-analyst', 'research-analyst'], kwesi: ['code-reviewer', 'writing-desk', 'research-analyst', 'deck-builder', 'data-analyst'] }
  for (const [h, names] of Object.entries(stars)) for (const n of names) await apiAs(tok[h], `/api/reef/projects/openlobs/${n}/star`, { method: 'POST', body: '{}' })
  const post = async (h, body) => (await (await apiAs(tok[h], '/api/reef/posts', { method: 'POST', body: JSON.stringify(body) })).json())
  const ask = async (h, body) => (await (await apiAs(tok[h], '/api/reef/questions', { method: 'POST', body: JSON.stringify(body) })).json())
  const p1 = await post('efua', { text: 'Added the Ghana books and tax agent to my shop assistant. It looks up the current VAT rule every time instead of guessing, which is exactly what I needed.', projectId: 'openlobs__ghana-books-and-tax' })
  await post('kwesi', { text: 'Made a dispatch helper from the writing desk project. Changed the instructions to plain language for drivers. Forks are open if you want it.' })
  const q = await ask('yaw_o', { title: 'How do I make a task wait for my OK before it sends an email?', text: 'I want the task to draft the email and stop. Where do I set that?', tags: ['tasks', 'approvals'] })
  const a = await (await apiAs(tok.kwesi, `/api/reef/posts/${q.id}/replies`, { method: 'POST', body: JSON.stringify({ text: 'You do not need to set anything. Anything that sends, pays or deletes stops and asks first. Tick "Let it use a browser" only if the site has no connected app.' }) })).json()
  await apiAs(tok.yaw_o, `/api/reef/posts/${a.id}/accept`, { method: 'POST', body: '{}' }).catch(() => {})
  await post('yaw_o', { text: 'Tip: when you add an agent from the Reef, read what it needs first. Anything that reaches into an account starts switched off.' })
  await apiAs(tok.kwesi, `/api/reef/posts/${p1.id}/like`, { method: 'POST', body: '{}' }); await apiAs(tok.yaw_o, `/api/reef/posts/${p1.id}/like`, { method: 'POST', body: '{}' })
  await apiAs(tok.efua, `/api/reef/people/kwesi/follow`, { method: 'POST', body: '{}' })
  notes.reefSeed = out
  note(`[reef] seeded: ${JSON.stringify(out)}`)
  return true
}
async function clearAgents() { try { const l = await (await api('/api/agents')).json(); for (const a of (Array.isArray(l) ? l : l.agents || [])) await api(`/api/agents/${a.id}`, { method: 'DELETE' }).catch(() => {}) } catch {} }
const scrollSmooth = async (f, page, dy, steps = 24, gap = 40) => { const v = page.viewportSize(); await f.glide(v.width * 0.5, v.height * 0.55, 500); for (let i = 0; i < steps; i++) { await page.mouse.wheel(0, dy / steps); await sleep(gap) } }

let reefSeeded = false
async function reefScene(browser) {
  if (!reefSeeded) { if (!(await seedReef())) return false; reefSeeded = true }
  for (let attempt = 0; attempt < 3; attempt++) {
    const m = await pickModel('google')
    if (!m) { note('[reef] no Gemini model had room'); return false }
    note(`[reef] attempt ${attempt + 1} with ${m}`)
    await clearChats(); await clearAgents()
    // A previous attempt may have shared a copy; take it down so the name is free again.
    await api('/api/reef/projects/ama/bakery-deck-builder', { method: 'DELETE' }).catch(() => {})
    const f = new Film('reef'); const page = await f.open(browser, m, '/reef')
    await page.getByText(/The Reef|Trending|For you/i).first().waitFor({ timeout: 30_000 }).catch(() => {})
    await f.start(); await sleep(2200)
    f.mark('start'); await f.shot('home')
    // The community, then the ready-made agents.
    await scrollSmooth(f, page, 520, 26, 45); await sleep(1500); f.mark('feed-scrolled'); await f.shot('feed')
    await scrollSmooth(f, page, -520, 18, 30); await sleep(500)
    await f.click(page.getByRole('link', { name: 'Projects' }).first(), 800); await sleep(2200); f.mark('projects'); await f.shot('projects')
    await f.click(page.getByLabel('Search projects'), 700); await f.type('deck', 120); await sleep(1800); f.mark('searched'); await f.shot('searched')
    await f.click(page.getByRole('link', { name: /deck-builder/ }).first(), 800); await sleep(2600); f.mark('project'); await f.shot('project')
    await scrollSmooth(f, page, 360, 18, 40); await sleep(1400); await scrollSmooth(f, page, -360, 14, 30); await sleep(400)
    await f.click(page.getByRole('tab', { name: /^Needs/ }).first(), 800); await sleep(2800); f.mark('needs'); await f.shot('needs')
    await f.click(page.getByRole('button', { name: 'Add to OpenLobs' }).first(), 800); await sleep(2600); f.mark('install-dialog'); await f.shot('install-dialog')
    await f.click(page.getByRole('button', { name: 'Add to my agents' }).first(), 800); await sleep(1800); f.mark('added'); await f.shot('added')
    await f.click(page.getByRole('button', { name: 'Open agents' }).first(), 700); await sleep(2400); f.mark('agents'); await f.shot('agents')
    const card = page.locator('li').filter({ hasText: 'From The Reef' }).first()
    await f.click(card.getByRole('button', { name: 'Chat' }), 800); await sleep(2200); f.mark('chat-with-agent'); await f.shot('chat-with-agent')
    await f.click(page.locator('textarea').first(), 700)
    await f.type(DECK_PROMPT, 22); await sleep(500); await page.keyboard.press('Enter'); f.mark('sent')
    // The agent works for real: it may load a skill, then writes the deck file.
    const t0 = Date.now(); let fileAt = null
    while ((Date.now() - t0) / 1000 < (LOCAL ? 10 : 240) && fileAt == null) { await sleep(1500); if (/PowerPoint presentation/i.test(await page.evaluate(() => document.body.innerText).catch(() => ''))) fileAt = f.mark('deck-file') }
    const done = await f.settle(300, 14); f.mark('answer-done')
    const text = await page.evaluate(() => document.body.innerText)
    note(`[reef] deck file=${fileAt != null} settled=${done}`)
    await f.shot('deck-answer')
    if (!LOCAL && (fileAt == null || /free allowance|rate limit|busy right now|reached its/i.test(text.slice(-1500)))) { note(`[reef] ${m} did not make a deck, trying again`); gone.add(m); await f.stop(false); continue }
    await sleep(1500)
    try {
      const openBtn = page.getByRole('button', { name: 'Open', exact: true }).last()
      await openBtn.evaluate(el => el.scrollIntoView({ block: 'center', behavior: 'smooth' })); await sleep(1400)
      await f.click(openBtn, 800); await sleep(3500); f.mark('deck-open'); await f.shot('deck-open')
      for (const n of [2, 3, 4, 5, 6]) { await f.click(page.getByRole('button', { name: new RegExp(`^Slide ${n}:`) }).first(), 600); await sleep(1700); if (n === 4) await f.shot('deck-slide-4') }
      f.mark('deck-flipped'); await f.shot('deck-flipped')
    } catch (e) { note(`[reef] open deck: ${redact(e.message).slice(0, 140)}`) }
    // Back to the Reef: share a copy of it.
    // Back to The Reef from the sidebar (its group may need opening first).
    const reefLink = page.getByRole('link', { name: /^The Reef$/ }).first()
    if (!(await reefLink.isVisible().catch(() => false))) { await f.click(page.getByRole('button', { name: /Explore/ }).first(), 600).catch(() => {}); await sleep(900) }
    if (await reefLink.isVisible().catch(() => false)) await f.click(reefLink, 700).catch(() => {})
    if (!/\/reef/.test(page.url())) { note('[reef] sidebar link not found, opening The Reef by address'); await page.goto(`${BASE}/reef`, { waitUntil: 'domcontentloaded' }) }
    await sleep(2200); f.mark('back-in-reef'); await f.shot('back-in-reef')
    await f.click(page.getByRole('link', { name: 'Projects' }).first(), 800); await sleep(1800)
    await f.click(page.getByRole('button', { name: 'Share' }).first(), 800); await sleep(2200); f.mark('share-dialog'); await f.shot('share-dialog')
    const name = page.getByPlaceholder('shop-assistant')
    await f.click(name, 600); await page.keyboard.press('Control+A'); await f.type('bakery-deck-builder', 50); await sleep(400)
    const readme = page.locator('textarea').nth(1)
    await f.click(readme, 700); await page.keyboard.press('Control+End')
    const bad = '\n\nAPI key: example-key-0123456789abcdef\n'
    await f.type(bad, 45); await sleep(700)
    await f.click(page.getByRole('button', { name: 'Share', exact: true }).last(), 800); await sleep(1800)
    // The check refuses it, and says why: scroll the form down to the message.
    await scrollSmooth(f, page, 900, 22, 45); await sleep(2200); f.mark('scan-blocked'); await f.shot('scan-blocked')
    const blockedSeen = /This cannot be shared yet/i.test(await page.evaluate(() => document.body.innerText))
    note(`[reef] the check refused the pasted key: ${blockedSeen}`)
    await sleep(1200)
    // Take the key out and share again.
    await scrollSmooth(f, page, -900, 22, 25); await sleep(500)
    await f.click(readme, 700); await page.keyboard.press('Control+End')
    for (let i = 0; i < bad.length; i++) { await page.keyboard.press('Backspace'); await sleep(22) }
    await sleep(900)
    await f.click(page.getByRole('button', { name: 'Share', exact: true }).last(), 800)
    await page.getByText(/Shared to The Reef|Published version/).first().waitFor({ timeout: 20_000 }).catch(() => {})
    await sleep(3200); f.mark('shared'); await f.shot('shared')
    f.mark('end')
    const dur = await f.stop()
    notes.scenes.reef = { model: m, seconds: dur, marks: f.marks, attempt: attempt + 1, scanBlocked: blockedSeen }
    return true
  }
  return false
}

;(async () => {
  let ok = false, browser
  try {
    if (!usable.length) throw new Error('No model key is set')
    if (!(await waitForApp())) throw new Error('The app did not start')
    if (LOCAL) token = 'ama'
    else {
      const r = await fetch(`${AUTH}/identitytoolkit.googleapis.com/v1/accounts:signUp?key=demo`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ email: EMAIL, password: PASSWORD, returnSecureToken: true, displayName: 'Ama' }) })
      token = (await r.json()).idToken
    }
    if (!token) throw new Error('The sign-in emulator gave no token')
    for (const u of ['/src/pages/chat/%5Bid%5D.vue', '/src/pages/index.vue', '/src/pages/tasks/%5Bid%5D.vue', '/src/pages/agents/index.vue', '/src/pages/settings.vue', '/src/pages/workflows/index.vue', '/src/pages/workflows/%5Bid%5D.vue', '/src/pages/reef/index.vue', '/src/pages/reef/projects.vue', '/src/pages/reef/%5Bowner%5D/%5Brepo%5D.vue']) { try { await fetch(`${BASE}${u}`) } catch {} }
    browser = await chromium.launch(process.env.FILM_CHROMIUM ? { executablePath: process.env.FILM_CHROMIUM } : {})
    const results = {}
    if (!LOCAL) await prewarm(browser)
    const tryScene = async (name, fn) => { for (let i = 0; i < 2; i++) { try { if (await fn(browser)) return true } catch (e) { note(`[${name}] stopped: ${redact(e.message).slice(0, 220)}`); await diag(name) } } return false }
    if (ONLY.includes('project')) results.project = await projectScene(browser)
    if (ONLY.includes('specialist')) results.specialist = await specialistScene(browser)
    if (ONLY.includes('automation')) results.automation = await tryScene('automation', automationScene)
    if (ONLY.includes('reef')) results.reef = await tryScene('reef', reefScene)
    notes.results = results
    ok = Object.values(results).every(Boolean)
  } catch (e) { note(`FAILED: ${redact(e.message)}`) } finally {
    if (browser) await browser.close().catch(() => {})
    fs.writeFileSync(`${OUT}/server-log.txt`, redact(serverLog).slice(-60_000))
    save(); stopServer()
  }
  process.exit(ok ? 0 : 1)
})()
