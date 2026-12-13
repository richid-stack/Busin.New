// Throwaway: opens other open-source assistants (run locally in Docker on the runner, nothing external) and screenshots their screens
// so we can compare design. Usage: node shots.mjs <app> <baseUrl>
import { chromium } from 'playwright'
import fs from 'node:fs'
const [app, base] = process.argv.slice(2)
const out = `shots/${app}`
fs.mkdirSync(out, { recursive: true })
const browser = await chromium.launch()
const desk = { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 1.5 }
const phone = { viewport: { width: 390, height: 844 }, deviceScaleFactor: 2, isMobile: true, hasTouch: true }
const ctx = (o = {}, scheme = 'light') => browser.newContext({ ...desk, ...o, colorScheme: scheme })
const log = (...a) => console.log(...a)
async function shot(page, name) { await page.waitForTimeout(1800); await page.screenshot({ path: `${out}/${name}.png` }); log('shot', name, page.url()) }
async function go(page, path, name) {
  try {
    await page.goto(base + path, { waitUntil: 'domcontentloaded', timeout: 45000 })
    await page.waitForLoadState('networkidle', { timeout: 12000 }).catch(() => {})
    await page.getByRole('button', { name: /okay, let.?s go|got it|dismiss/i }).first().click({ timeout: 1500 }).catch(() => {})
    await shot(page, name)
  } catch (e) { log('FAIL', name, String(e.message).split('\n')[0]) }
}
const tryDo = async (label, fn) => { try { await fn() } catch (e) { log('skip', label, String(e.message).split('\n')[0]) } }
const clickBtn = (page, re) => page.getByRole('button', { name: re }).first().click({ timeout: 3500 })
const fillLabel = (page, re, v) => page.getByLabel(re).first().fill(v, { timeout: 3500 })

const flows = {
  async openwebui(page) {
    await go(page, '/', '01-home')
    for (const [p, n] of [['/workspace/models', '02-models'], ['/workspace/knowledge', '03-knowledge'], ['/workspace/tools', '04-tools'], ['/workspace/prompts', '05-prompts'], ['/admin/settings', '06-admin-settings'], ['/notes', '07-notes'], ['/playground', '08-playground']]) await go(page, p, n)
    await go(page, '/', '09-home-again')
    await tryDo('user menu', async () => { await page.locator('button[aria-label*="ser" i], button:has(img[alt*="rofile" i])').first().click({ timeout: 4000 }); await shot(page, '10-user-menu') })
    await tryDo('settings', async () => { await page.getByText(/^Settings$/).first().click({ timeout: 4000 }); await shot(page, '11-settings') })
  },
  async librechat(page) {
    await go(page, '/register', '01-register')
    await tryDo('register', async () => {
      await page.fill('input[name="name"]', 'Test User'); await page.fill('input[name="username"]', 'tester')
      await page.fill('input[name="email"]', 'test@example.com'); await page.fill('input[name="password"]', 'Passw0rd!2345'); await page.fill('input[name="confirm_password"]', 'Passw0rd!2345')
      await page.click('button[type="submit"]'); await page.waitForTimeout(6000)
    })
    if (page.url().includes('/login')) await tryDo('login', async () => { await page.fill('input[name="email"]', 'test@example.com'); await page.fill('input[name="password"]', 'Passw0rd!2345'); await page.click('button[type="submit"]'); await page.waitForTimeout(5000) })
    await go(page, '/c/new', '02-new-chat')
    await tryDo('model menu', async () => { await page.locator('#new-conversation-menu, [aria-label*="model" i]').first().click({ timeout: 4000 }); await shot(page, '03-model-menu') })
    await go(page, '/agents', '04-agents')
    await go(page, '/c/new', '05-new-chat-again')
    await tryDo('settings', async () => { await page.locator('button:has-text("Test User"), [data-testid="nav-user"]').first().click({ timeout: 4000 }); await shot(page, '06-user-menu'); await page.getByText(/^Settings$/).first().click({ timeout: 4000 }); await shot(page, '07-settings') })
  },
  async lobechat(page) {
    for (const [p, n] of [['/', '01-home'], ['/chat', '02-chat'], ['/discover', '03-discover'], ['/discover/assistant', '04-discover-assistants'], ['/discover/mcp', '05-discover-mcp'], ['/settings/provider', '06-providers'], ['/files', '07-files'], ['/image', '08-image']]) await go(page, p, n)
  },
  async anythingllm(page) {
    await go(page, '/', '01-first')
    for (let i = 2; i < 9; i++) {
      const ok = await page.getByRole('button', { name: /get started|next|continue|skip|save|create|finish|submit|go to|let.?s/i }).first().click({ timeout: 3500 }).then(() => true).catch(() => false)
      if (!ok) break
      await page.waitForTimeout(1500); await shot(page, `0${i}-step`)
    }
    await go(page, '/', '09-after')
    await go(page, '/settings/llm-preference', '10-settings-llm')
    await go(page, '/settings/agent-skills', '11-settings-skills')
  },
  async n8n(page) {
    await go(page, '/setup', '01-setup')
    await tryDo('setup', async () => {
      await fillLabel(page, /email/i, 'test@example.com'); await fillLabel(page, /first name/i, 'Test'); await fillLabel(page, /last name/i, 'User'); await fillLabel(page, /password/i, 'Passw0rd!2345')
      await clickBtn(page, /next|continue|create|get started/i); await page.waitForTimeout(5000); await shot(page, '02-after-setup')
    })
    for (let i = 0; i < 3; i++) await clickBtn(page, /skip|get started|close|continue|next/i).then(() => page.waitForTimeout(1500)).catch(() => {})
    await go(page, '/home/workflows', '03-home')
    const node = (name, type, v, pos, parameters = {}) => ({ id: name.toLowerCase().replace(/\W+/g, '-'), name, type, typeVersion: v, position: pos, parameters })
    const wf = {
      name: 'Order triage',
      nodes: [
        node("When clicking 'Execute workflow'", 'n8n-nodes-base.manualTrigger', 1, [0, 0]),
        node('Edit Fields', 'n8n-nodes-base.set', 3.4, [240, 0], { assignments: { assignments: [{ id: 'a1', name: 'customer', value: 'Ama Boateng', type: 'string' }, { id: 'a2', name: 'amount', value: 450, type: 'number' }] }, options: {} }),
        node('If', 'n8n-nodes-base.if', 2.2, [480, 0], { conditions: { options: { caseSensitive: true, leftValue: '', typeValidation: 'strict' }, conditions: [{ id: 'c1', leftValue: '={{ $json.amount }}', rightValue: 300, operator: { type: 'number', operation: 'gt' } }], combinator: 'and' }, options: {} }),
        node('Big order', 'n8n-nodes-base.noOp', 1, [740, -100]),
        node('Small order', 'n8n-nodes-base.noOp', 1, [740, 100]),
        node('AI Agent', '@n8n/n8n-nodes-langchain.agent', 2.2, [480, 320]),
      ],
      connections: {
        "When clicking 'Execute workflow'": { main: [[{ node: 'Edit Fields', type: 'main', index: 0 }]] },
        'Edit Fields': { main: [[{ node: 'If', type: 'main', index: 0 }]] },
        If: { main: [[{ node: 'Big order', type: 'main', index: 0 }], [{ node: 'Small order', type: 'main', index: 0 }]] },
      },
      settings: { executionOrder: 'v1' },
    }
    const bid = await page.evaluate(() => localStorage.getItem('n8n-browserId')).catch(() => null)
    const hdr = bid ? { 'browser-id': bid } : {}
    let r = await page.context().request.post(base + '/rest/workflows', { data: wf, headers: hdr })
    log('create workflow', r.status(), 'browser-id', !!bid)
    if (r.status() === 401) {
      const l = await page.context().request.post(base + '/rest/login', { data: { emailOrLdapLoginId: 'test@example.com', password: 'Passw0rd!2345' }, headers: hdr })
      log('login api', l.status())
      r = await page.context().request.post(base + '/rest/workflows', { data: wf, headers: hdr }); log('create workflow retry', r.status())
    }
    const id = (await r.json().catch(() => ({})))?.data?.id
    if (id) {
      await go(page, `/workflow/${id}`, '07-canvas')
      await tryDo('execute', async () => { await page.locator('[data-test-id="execute-workflow-button"]').first().click({ timeout: 5000 }); await page.waitForTimeout(4000); await shot(page, '08-executed') })
      await tryDo('node panel', async () => { await page.locator('[data-test-id="canvas-node"], .vue-flow__node').filter({ hasText: /^\s*If\s*$|If/ }).first().dblclick({ timeout: 5000 }); await page.waitForTimeout(2500); await shot(page, '09-node-panel'); await page.keyboard.press('Escape') })
      await tryDo('executions', async () => { await page.getByText('Executions', { exact: true }).first().click({ timeout: 4000 }); await page.waitForTimeout(2500); await shot(page, '10-executions') })
    }
    await go(page, '/workflow/new', '04-editor-empty')
    await tryDo('add node', async () => { await page.locator('[data-test-id="canvas-plus-button"], [data-test-id="node-creator-plus-button"]').first().click({ timeout: 4000 }); await shot(page, '05-node-picker') })
    await go(page, '/home/credentials', '06-credentials')
  },
  async dify(page) {
    await go(page, '/install', '01-install')
    await tryDo('install', async () => {
      await page.fill('input[name="email"]', 'test@example.com'); await page.fill('input[name="name"]', 'tester'); await page.fill('input[name="password"]', 'Passw0rd!2345')
      await clickBtn(page, /set up|continue|next|install/i); await page.waitForTimeout(6000); await shot(page, '02-after-install')
    })
    if (/signin|login|install/.test(page.url())) await tryDo('login', async () => {
      await page.fill('input[type="email"], input[name="email"]', 'test@example.com'); await page.fill('input[type="password"]', 'Passw0rd!2345'); await clickBtn(page, /sign in|log in|continue/i); await page.waitForTimeout(6000); await shot(page, '03-after-login')
    })
    await go(page, '/apps', '04-studio')
    const dsl = (process.env.DSL_DIR || '') + '/test_complex_branch.yml'
    log('dsl file exists', fs.existsSync(dsl), dsl)
    await tryDo('import dsl', async () => {
      await page.getByText('Import App', { exact: true }).first().click({ timeout: 8000 }); await page.waitForTimeout(1500)
      const [fc] = await Promise.all([page.waitForEvent('filechooser', { timeout: 8000 }), page.getByText('Browse', { exact: true }).first().click()])
      await fc.setFiles(dsl); await page.waitForTimeout(2500); await shot(page, '05b-file-chosen')
      await page.getByRole('button', { name: /create/i }).last().click({ timeout: 5000 }); await page.waitForTimeout(10000); await shot(page, '06-imported')
      await page.getByRole('button', { name: /confirm|import|got it/i }).last().click({ timeout: 3000 }).catch(() => {}); await page.waitForTimeout(8000)
    })
    if (!/\/workflow|\/chatflow|\/app\//.test(page.url())) await tryDo('blank workflow', async () => {
      await go(page, '/apps', '04b-studio-again')
      await page.getByText('Create from Blank', { exact: true }).first().click({ timeout: 6000 }); await page.waitForTimeout(1500); await shot(page, '05c-blank-dialog')
      await page.getByText(/^Workflow$/).first().click({ timeout: 4000 }).catch(() => {})
      await page.getByPlaceholder(/name/i).first().fill('Order triage').catch(() => {})
      await page.getByRole('button', { name: /^create$/i }).last().click({ timeout: 4000 }); await page.waitForTimeout(9000)
    })
    log('url before canvas', page.url())
    await tryDo('canvas', async () => { await shot(page, '07-canvas'); await page.locator('.react-flow__node').nth(1).click({ timeout: 6000 }); await page.waitForTimeout(2000); await shot(page, '08-node-selected') })
    await tryDo('run', async () => { await page.getByRole('button', { name: /^run|test run|preview/i }).first().click({ timeout: 4000 }); await page.waitForTimeout(2500); await shot(page, '09-run-panel') })
    for (const [pth, n] of [['/explore/apps', '10-explore'], ['/datasets', '11-knowledge'], ['/tools', '12-tools'], ['/plugins', '13-plugins']]) await go(page, pth, n)
  },
  async flowise(page) {
    for (const [p, n] of [['/', '01-home'], ['/chatflows', '02-chatflows'], ['/agentflows', '03-agentflows'], ['/marketplaces', '04-marketplaces'], ['/tools', '05-tools'], ['/credentials', '06-credentials'], ['/canvas', '07-canvas']]) await go(page, p, n)
  },
  async activepieces(page) {
    await go(page, '/sign-up', '01-signup')
    await tryDo('signup', async () => {
      await fillLabel(page, /first name/i, 'Test'); await fillLabel(page, /last name/i, 'User'); await fillLabel(page, /email/i, 'test@example.com'); await fillLabel(page, /password/i, 'Passw0rd!2345')
      await clickBtn(page, /sign up|create|continue/i); await page.waitForTimeout(7000); await shot(page, '02-after-signup')
    })
    await go(page, '/flows', '03-flows')
    await tryDo('new flow', async () => { await clickBtn(page, /new flow|create flow/i); await page.waitForTimeout(2000); await shot(page, '04-new-flow-menu'); await page.getByText(/from scratch/i).first().click({ timeout: 3000 }); await page.waitForTimeout(5000); await shot(page, '05-editor') })
  },
}
const run = flows[app]
if (!run) { log('unknown app'); process.exit(1) }
let c = await ctx(); let p = await c.newPage(); await run(p)
// dark pass and phone pass of the first screen
if (!['n8n', 'dify', 'librechat', 'activepieces'].includes(app)) {
  c = await ctx({}, 'dark'); p = await c.newPage(); await go(p, '/', 'dark-home')
  c = await ctx(phone); p = await c.newPage(); await go(p, '/', 'phone-home')
}
await browser.close()
