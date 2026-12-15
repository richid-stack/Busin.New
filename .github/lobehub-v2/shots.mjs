// Signs up a throwaway account in a local LobeHub v2 and screenshots its screens (desktop light, dark, phone).
import { chromium, devices } from 'playwright'
import fs from 'node:fs'
import { execSync } from 'node:child_process'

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

// 3. the welcome flow (new accounts land here first), then mark it finished and enter the app
await go(page, '/', '02-onboarding-welcome', 'load')
const start = page.getByRole('button', { name: /get started/i }).first()
if (await start.count()) { await start.click({ timeout: 5000 }).catch(() => {}); await shot(page, '03-onboarding-step2') }
try {
  execSync(`docker exec lh-pg psql -U postgres -d lobechat -c "UPDATE users SET onboarding='{\\"version\\":1,\\"finishedAt\\":\\"2026-12-15T00:00:00.000Z\\"}'::jsonb, is_onboarded=true"`, { stdio: 'inherit' })
} catch (e) { log('db update failed', e.message.split('\n')[0]) }
await go(page, '/', '04-home', 'load')
await page.waitForTimeout(2500)
await shot(page, '05-home-settled')

// 4. links found in the sidebar
const hrefs = await page.evaluate(() => [...new Set([...document.querySelectorAll('a[href^="/"]')].map(a => a.getAttribute('href')))].filter(h => h && !h.startsWith('/api') && h.length < 70)).catch(() => [])
log('sidebar links', JSON.stringify(hrefs))

// 5. known routes plus discovered links
const routes = ['/agent', '/marketplace', '/marketplace/agent', '/marketplace/model', '/marketplace/provider', '/marketplace/mcp', '/marketplace/skill', '/image', '/video', '/music', '/memory', '/resource', '/page', '/tasks', '/projects', '/dashboard',
  '/settings', '/settings/profile', '/settings/appearance', '/settings/conversation', '/settings/provider', '/settings/service-model', '/settings/skill', '/settings/mcp', '/settings/memory', '/settings/stats', '/settings/about', '/settings/advanced', '/settings/security', '/settings/hotkey', '/settings/storage', '/settings/apikey', '/settings/labs', '/settings/notification', '/settings/automations', '/settings/connector']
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

// 7. interactions: menus, pickers, hover states (coordinates are css px at 1440x900)
const tryStep = async (name, fn) => { try { await fn() ; await shot(page, name) } catch (e) { log('step failed', name, e.message.split('\n')[0]) } }
const esc = async () => { await page.keyboard.press('Escape'); await page.waitForTimeout(400) }
await go(page, '/', 'i00-home', 'load')
await tryStep('i01-home-model-picker', async () => { await page.getByText('DeepSeek V4.1 Flash').first().click({ timeout: 5000 }) })
await esc()
await tryStep('i02-home-no-device', async () => { await page.getByText('No device').first().click({ timeout: 5000 }) })
await esc()
await tryStep('i03-home-plus-menu', async () => { await page.mouse.click(551, 476) })
await esc()
await tryStep('i04-account-menu', async () => { await page.mouse.click(70, 29) })
await esc()
await tryStep('i05-sidebar-search', async () => { await page.mouse.click(261, 29) })
await esc()
await tryStep('i06-ctrl-k', async () => { await page.keyboard.press('Control+k') })
await esc()
await tryStep('i07-slash-menu', async () => { const b = page.locator('[contenteditable="true"], textarea').first(); await b.click(); await page.keyboard.type('/') })
await page.keyboard.press('Backspace'); await esc()
await tryStep('i08-at-menu', async () => { await page.keyboard.type('@') })
await page.keyboard.press('Backspace'); await esc()
await tryStep('i09-agent-row-menu', async () => { await page.getByText('Lobe AI').first().click({ button: 'right', timeout: 5000 }) })
await esc()
await tryStep('i10-add-agent', async () => { await page.getByText('Add agent').first().click({ timeout: 5000 }) })
await esc()
await tryStep('i11-top-right-controls', async () => { await page.mouse.click(1411, 29) })
await esc()
await tryStep('i12-sidebar-collapsed', async () => { await page.mouse.click(236, 29) })
await page.mouse.click(30, 29).catch(() => {})
await go(page, '/agent/' + (hrefs.find(h => h.startsWith('/agent/')) || '').split('/')[2], 'i13-agent', 'load')
await tryStep('i14-agent-switcher', async () => { await page.mouse.click(132, 29) })
await esc()
await tryStep('i15-agent-settings-gear', async () => { await page.mouse.click(261, 29) })
await esc()
await tryStep('i16-topic-menu', async () => { await page.mouse.click(385, 29) })
await esc()
await tryStep('i17-manual-dropdown', async () => { await page.getByText('Manual').first().click({ timeout: 5000 }) })
await esc()
await tryStep('i18-agent-model-picker', async () => { await page.getByText('DeepSeek V4.1 Flash').first().click({ timeout: 5000 }) })
await esc()
await tryStep('i19-workspace-panel-toggle', async () => { await page.mouse.click(1383, 29) })
await esc()
await go(page, '/marketplace/app', 'i20-marketplace-apps', 'load')
await tryStep('i21-app-card-click', async () => { await page.getByText('Linear').first().click({ timeout: 5000 }) })
await esc()
await go(page, '/tasks', 'i22-tasks', 'load')
await tryStep('i23-task-template-add', async () => { await page.getByText('Add task').first().click({ timeout: 5000 }) })
await esc()
await go(page, '/image', 'i24-generation', 'load')
await tryStep('i25-generation-type-switch', async () => { await page.getByText('Image').nth(1).click({ timeout: 5000 }) })
await esc()

// 8. dark mode
await page.emulateMedia({ colorScheme: 'dark' })
await go(page, '/', '98-dark-home', 'load')
await go(page, '/marketplace/app', '99-dark-marketplace')
await go(page, '/settings/profile', '99b-dark-settings')
await go(page, '/agent/' + (hrefs.find(h => h.startsWith('/agent/')) || '').split('/')[2], '99c-dark-agent', 'load')

// 9. phone: a real iPhone profile so LobeHub serves its mobile layout
const state = await ctx.storageState()
const ph = await browser.newContext({ ...devices['iPhone 13'], deviceScaleFactor: 2, storageState: state, colorScheme: 'light' })
const pp = await ph.newPage()
const agentPath = '/agent/' + (hrefs.find(h => h.startsWith('/agent/')) || '').split('/')[2]
await go(pp, '/', 'p0-phone-home', 'load')
await go(pp, agentPath, 'p1-phone-agent', 'load')
await go(pp, '/marketplace/app', 'p2-phone-marketplace', 'load')
await go(pp, '/marketplace/agent', 'p3-phone-agents', 'load')
await go(pp, '/settings/profile', 'p4-phone-settings', 'load')
await go(pp, '/settings', 'p5-phone-settings-menu', 'load')
await go(pp, '/tasks', 'p6-phone-tasks', 'load')
await go(pp, '/resource', 'p7-phone-library', 'load')
await go(pp, '/image', 'p8-phone-generation', 'load')
await shot(pp, 'p9-phone-sizes', 'viewport ' + JSON.stringify(await pp.evaluate(() => [innerWidth, innerHeight, navigator.userAgent.slice(0, 60)])))
await pp.goto(base + agentPath, { waitUntil: 'load' }).catch(() => {})
await pp.waitForTimeout(2000)
const pbox = pp.locator('[contenteditable="true"], textarea').first()
if (await pbox.count()) { await pbox.click().catch(() => {}); await pp.keyboard.type('Hello'); await shot(pp, 'p10-phone-typed') }
const dph = await browser.newContext({ ...devices['iPhone 13'], deviceScaleFactor: 2, storageState: state, colorScheme: 'dark' })
const dp = await dph.newPage()
await go(dp, '/', 'p11-phone-dark-home', 'load')
await go(dp, agentPath, 'p12-phone-dark-agent', 'load')

fs.writeFileSync(`${out}/manifest.json`, JSON.stringify(manifest, null, 1))
fs.writeFileSync(`${out}/page-errors.txt`, errors.slice(0, 80).join('\n'))
log('done,', manifest.length, 'shots,', errors.length, 'page errors')
await browser.close()
