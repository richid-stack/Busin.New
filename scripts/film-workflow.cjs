/**
 * The workflow filmed for the landing page's Automations section: "Morning brief for Akosua's Bakery".
 * Every step is one the Workflow Studio really has (schedule trigger, loop, HTTP request, set fields, if/else, AI step,
 * human approval). Nothing needs a connected app. It reads two public data services (the cedi's exchange rate and Accra's
 * forecast), has the AI write the note that fits the weather, waits for a person's approval, then posts the approved
 * text to an address. Step ids are letters and numbers only, so formulas such as `numbers.rain` can read them.
 */
const EDGE = { stroke: 'var(--ui-border-accented)', strokeWidth: 2 }
const RATES_URL = cur => `https://open.er-api.com/v6/latest/${cur}`
const FORECAST_URL = 'https://api.open-meteo.com/v1/forecast?latitude=5.56&longitude=-0.2&daily=precipitation_probability_max,temperature_2m_max&timezone=Africa%2FAccra&forecast_days=1'
const at = (c, r = 0) => ({ x: 80 + c * 330, y: 300 + r * 190 })

function morningBrief({ model, echoUrl, rainAt = 40, offline = false }) {
  const ai = (id, title, subtitle, prompt, pos, icon) => ({ id, type: 'agent', position: pos, data: { title, subtitle, icon, color: 'text-primary', subtype: 'gemini', model, prompt } })
  const nodes = [
    { id: 'trigger', type: 'trigger', position: at(0), data: { title: 'Every morning', subtitle: 'Schedule · 6:30', icon: 'i-lucide-clock', color: 'text-amber-500', subtype: 'schedule', schedule: { cron: '30 6 * * *', timezone: 'Africa/Accra' } } },
    { id: 'rates', type: 'logic', position: at(1, -1), data: { title: 'Cedi rates', subtitle: 'For each currency', icon: 'i-lucide-repeat', color: 'text-violet-500', subtype: 'loop',
      settings: { retries: 0, onError: 'stop' },
      config: { items: '["USD","EUR","GBP"]', maxItems: 3, stopOnError: true, body: { kind: 'http', config: { method: 'GET', url: RATES_URL('{{item}}'), headers: [], body: '', timeoutSec: 15 } } } } },
    { id: 'weather', type: 'action', position: at(1, 1), data: { title: 'Accra forecast', subtitle: 'Call an API', icon: 'i-lucide-globe', color: 'text-emerald-500', subtype: 'api',
      settings: { retries: 2, retryDelaySec: 3, onError: 'stop' },
      config: { method: 'GET', url: FORECAST_URL, headers: [], body: '', timeoutSec: 15 } } },
    { id: 'numbers', type: 'logic', position: at(2), data: { title: 'Pick out the numbers', subtitle: 'Shape data', icon: 'i-lucide-braces', color: 'text-violet-500', subtype: 'set', config: { fields: [
      { key: 'usd', value: 'rates.outputs[0].body.rates.GHS', mode: 'expression' },
      { key: 'eur', value: 'rates.outputs[1].body.rates.GHS', mode: 'expression' },
      { key: 'gbp', value: 'rates.outputs[2].body.rates.GHS', mode: 'expression' },
      { key: 'rain', value: 'weather.body.daily.precipitation_probability_max[0]', mode: 'expression' },
      { key: 'high', value: 'weather.body.daily.temperature_2m_max[0]', mode: 'expression' }
    ] } } },
    { id: 'wet', type: 'logic', position: at(3), data: { title: 'Rain likely today?', subtitle: 'Condition', icon: 'i-lucide-split', color: 'text-violet-500', subtype: 'if-else', condition: `numbers.rain >= ${rainAt}` } },
    ai('rainnote', 'Write the rainy-day note', 'AI', [
      "You write the morning note for the team at Akosua's Bakery in Osu, Accra.",
      'Today: {{numbers.rain}}% chance of rain, high of {{numbers.high}} degrees C.',
      'The cedi: GH₵ {{numbers.usd}} per US dollar, GH₵ {{numbers.eur}} per euro, GH₵ {{numbers.gbp}} per pound.',
      'Write the note in under 70 words, in two short parts: (1) rain is likely, so say what that means for deliveries today and ask customers to order early or collect; (2) the cedi rates, rounded to two decimals, and whether the cost of imported flour and sugar deserves a second look.',
      'Use only the numbers above. Do not invent anything else.'
    ].join('\n'), at(4, -1), 'i-lucide-cloud-rain'),
    ai('daynote', 'Write the morning note', 'AI', [
      "You write the morning note for the team at Akosua's Bakery in Osu, Accra.",
      'Today: {{numbers.rain}}% chance of rain, high of {{numbers.high}} degrees C.',
      'The cedi: GH₵ {{numbers.usd}} per US dollar, GH₵ {{numbers.eur}} per euro, GH₵ {{numbers.gbp}} per pound.',
      'Write the note in under 70 words, in two short parts: (1) the weather is fine, so deliveries run as normal; (2) the cedi rates, rounded to two decimals, and whether the cost of imported flour and sugar deserves a second look.',
      'Use only the numbers above. Do not invent anything else.'
    ].join('\n'), at(4, 1), 'i-lucide-sun'),
    { id: 'final', type: 'logic', position: at(5), data: { title: "Today's note", subtitle: 'Shape data', icon: 'i-lucide-braces', color: 'text-violet-500', subtype: 'set', config: { fields: [
      { key: 'text', value: 'rainnote.result || daynote.result', mode: 'expression' }
    ] } } },
    { id: 'review', type: 'approval', position: at(6), data: { title: 'Your approval', subtitle: 'Review & sign-off', icon: 'i-lucide-shield-alert', color: 'text-amber-500', subtype: 'review', approverRole: 'Admin',
      approvalPrompt: 'This is the note for the team today:\n\n{{final.text}}\n\nApprove to post it, or reject to stop.' } },
    { id: 'post', type: 'action', position: at(7), data: { title: 'Post to the team', subtitle: 'Call an API', icon: 'i-lucide-send', color: 'text-emerald-500', subtype: 'api',
      settings: { retries: 2, retryDelaySec: 3, onError: 'stop' },
      config: { method: 'POST', url: echoUrl, headers: [], body: '{{final.text}}', timeoutSec: 15 } } }
  ]
  if (offline) {
    const by = id => nodes.find(n => n.id === id)
    by('rates').data.config.body = { kind: 'set', config: { fields: [{ key: 'cur', value: '{{item}}', mode: 'text' }] } }
    Object.assign(by('weather').data, { subtype: 'set', subtitle: 'Shape data', config: { fields: [{ key: 'ok', value: 'true', mode: 'expression' }] } }); by('weather').type = 'logic'
    by('numbers').data.config.fields = ['usd', 'eur', 'gbp', 'rain', 'high'].map((key, i) => ({ key, value: String([10.94, 12.71, 14.33, 55, 31.2][i]), mode: 'expression' }))
    Object.assign(by('post').data, { subtype: 'set', config: { fields: [{ key: 'sent', value: '{{final.text}}', mode: 'text' }] } }); by('post').type = 'logic'
  }
  const e = (source, target, sourceHandle) => ({ id: `e-${source}${sourceHandle ? `-${sourceHandle}` : ''}-${target}`, source, target, ...(sourceHandle ? { sourceHandle } : {}), animated: true, style: EDGE })
  const edges = [
    e('trigger', 'rates'), e('trigger', 'weather'), e('rates', 'numbers'), e('weather', 'numbers'), e('numbers', 'wet'),
    e('wet', 'rainnote', 'true'), e('wet', 'daynote', 'false'), e('rainnote', 'final'), e('daynote', 'final'), e('final', 'review'), e('review', 'post')
  ]
  return {
    title: "Morning brief for Akosua's Bakery",
    description: "Every morning at 6:30, checks the cedi and Accra's rain forecast, writes the day's note, and posts it once you approve.",
    status: 'draft', nodes, edges
  }
}

module.exports = { morningBrief, RATES_URL, FORECAST_URL }
