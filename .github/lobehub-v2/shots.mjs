// Signs up a throwaway account in a local LobeHub v2 and screenshots its screens (desktop light, dark, phone).
import { chromium } from 'playwright'
import fs from 'node:fs'

const base = process.argv[2] || 'http://localhost:3210'
const out = '/tmp/pw/shots'
fs.mkdirSync(out, { recursive: true })
const manifest = []
const log = (...a) => console.log(...a)
const email = 'lab.user@example.com'
const password = 'LabPass-12345!'

const browser = await chromium.launch()
const mkCtx = (opts = {}) => browser.newContext({ viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5, ...opts })

async function shot(page, name, note = '') {
  await page.waitForTimeout(2500)
  try {
    await page.screenshot({ path: `${out}/${name}.png` })
    const title = await page.title().catch(() => '')
    const h = await page.evaluate(() => (document.querySelector('h1,h2')?.textContent || '').trim().slice(0, 80)).catch(() => '')
    manifest.push({ name, url: page.url().replace(base, ''), title, h, note })
    log('shot', name, page.url().replace(base, ''), '|', title, '|', h)
  } catch (e) { log('shot failed', name, e.message) }
}
async function go(page, path, name, wait = 'domcontentloaded') {
  try { await page.goto(base + path, { waitUntil: wait, timeout: 60000 }) } catch (e) { log('goto issue', path, e.message.split('\n')[0]) }
  await shot(page, name)
}

const ctx = await mkCtx({ colorScheme: 'light' })
const page = await ctx.newPage()
const errors = []
page.on('pageerror', e => errors.push('PAGEERR ' + e.message.slice(0, 200)))
page.on('console', m => { if (m.type() === 'error') errors.push('CONSOLE ' + m.text().slice(0, 200)) })

// 1. sign-in and sign-up screens (before an account exists)
await go(page, '/signin', '00-signin')
await go(page, '/signup', '01-signup')

// 2. make the throwaway account (API first, form as fallback)
const r = await ctx.request.post(base + '/api/auth/sign-up/email', { data: { email, password, name: 'Lab User' }, headers: { origin: base } }).catch(e => ({ status: () => 0, text: async () => e.message }))
log('sign-up api', r.status(), (await r.text().catch(() => '')).slice(0, 200))
if (r.status() >= 400 || r.status() === 0) {
  const s = await ctx.request.post(base + '/api/auth/sign-in/email', { data: { email, password }, headers: { origin: base } }).catch(() => null)
  log('sign-in api', s ? s.status() : 'none')
}

// 3. the app
await go(page, '/', '02-home', 'load')
if (/signin|signup|onboarding/.test(page.url())) log('landed on', page.url())
// try to get past any welcome steps
for (let i = 0; i < 4; i++) {
  const btn = page.getByRole('button', { name: /skip|later|continue|start|get started|next|done/i }).first()
  if (await btn.count()) { await btn.click({ timeout: 3000 }).catch(() => {}); await page.waitForTimeout(1500) } else break
}
await shot(page, '03-home-after-welcome')

// 4. links found in the sidebar
const hrefs = await page.evaluate(() => [...new Set([...document.querySelectorAll('a[href^="/"]')].map(a => a.getAttribute('href')))].filter(h => h && !h.startsWith('/api') && h.length < 60)).catch(() => [])
log('sidebar links', JSON.stringify(hrefs))

// 5. known routes plus discovered links
const routes = ['/agent', '/community', '/community/agent', '/community/mcp', '/community/model', '/community/provider', '/image', '/video', '/music', '/memory', '/resource', '/page', '/tasks', '/task', '/projects', '/dashboard',
  '/settings', '/settings/profile', '/settings/appearance', '/settings/provider', '/settings/provider/all', '/settings/chat-appearance', '/settings/agent', '/settings/tts', '/settings/storage', '/settings/skill', '/settings/stats', '/settings/about', '/settings/advanced', '/settings/security', '/settings/proxy', '/settings/hotkey', '/settings/memory', '/settings/system-agent', '/settings/common', '/settings/usage']
const seen = new Set()
let n = 10
for (const p of [...routes, ...hrefs]) {
  if (seen.has(p) || n > 90) continue
  seen.add(p)
  await go(page, p, `${n++}-${p.replace(/[^a-z0-9]+/gi, '_').replace(/^_|_$/g, '') || 'root'}`)
}

// 6. send one message (no model key is set, so this shows what a first message does)
await go(page, '/', '95-chat-before', 'load')
const box = page.locator('[contenteditable="true"], textarea').first()
if (await box.count()) {
  await box.click({ timeout: 5000 }).catch(() => {})
  await page.keyboard.type('Hello, what can you do?')
  await shot(page, '96-chat-typed')
  await page.keyboard.press('Enter')
  await page.waitForTimeout(5000)
  await shot(page, '97-chat-sent')
}

// 7. dark mode
await page.emulateMedia({ colorScheme: 'dark' })
await go(page, '/', '98-dark-home', 'load')
await go(page, '/community', '99-dark-community')
await go(page, '/settings', '99b-dark-settings')

// 8. phone
const state = await ctx.storageState()
const ph = await browser.newContext({ viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true, storageState: state, colorScheme: 'light' })
const pp = await ph.newPage()
await go(pp, '/', 'p0-phone-home', 'load')
await go(pp, '/community', 'p1-phone-community')
await go(pp, '/settings', 'p2-phone-settings')
await go(pp, '/agent', 'p3-phone-agent')

fs.writeFileSync(`${out}/manifest.json`, JSON.stringify(manifest, null, 1))
fs.writeFileSync(`${out}/page-errors.txt`, errors.slice(0, 80).join('\n'))
log('done,', manifest.length, 'shots,', errors.length, 'page errors')
await browser.close()
