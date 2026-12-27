// A manager's full session in a real browser. PLAYWRIGHT=<path to playwright-core> CHROME=<binary> node tests/browser.cjs <url> <shots folder>
const { chromium } = require(process.env.PLAYWRIGHT || 'playwright-core')
const assert = require('assert')
const [url, out] = process.argv.slice(2)
const size = { desktop: { width: 1280, height: 860 }, phone: { width: 390, height: 844 } }

async function session(b, name, viewport) {
  const x = await b.newContext({ viewport, reducedMotion: 'reduce', acceptDownloads: true, permissions: ['clipboard-read', 'clipboard-write'], colorScheme: 'light' })
  const p = await x.newPage(), bad = []
  p.setDefaultTimeout(8000)
  p.on('console', (m) => ['error', 'warning'].includes(m.type()) && bad.push(m.text())); p.on('pageerror', (e) => bad.push(String(e)))
  const shot = (n) => p.screenshot({ path: `${out}/${name}-${n}.png` })
  const idle = () => p.waitForFunction(() => document.querySelector('.memo, .page, .adjust') && document.querySelector('.memo')?.getAttribute('aria-busy') !== 'true')
  const say = async (t) => { await p.fill('#push', t); await p.click('.bar >> text=Send'); await p.waitForFunction((x) => document.querySelector('.bar .you')?.textContent.replace(/\u2060/g, '') === x, t); await idle() }
  const codes = () => p.$$eval('.who h3', (h) => h.map((x) => x.textContent))
  const tab = async (t, wait) => { await p.click(`.tabs >> text=${t}`); await p.waitForSelector(wait); assert(!(await p.evaluate(() => document.documentElement.scrollWidth > innerWidth)), `${name} ${t} scrolls sideways`); await shot(t) }
  const act = async (t) => { await p.click('[aria-label="Find a creator or action"]'); await p.fill('.finder input', t); await p.keyboard.press('Enter') }

  await p.goto(url); await p.waitForSelector('.huge'); await shot('home')
  assert(!(await p.evaluate(() => document.documentElement.scrollWidth > innerWidth)), `${name} home scrolls sideways`)
  const first0 = await p.textContent('.huge')
  await p.click('.word >> nth=0'); await shot('band'); assert((await p.locator('.choices').boundingBox()).height < (name === 'phone' ? 420 : 220), 'choices box too tall'); await p.click('.choices >> text=wireless earbuds'); await p.waitForFunction((x) => document.querySelector('.huge') && document.querySelector('.huge').textContent !== x, first0)
  await p.click('.word >> nth=2'); await p.locator('#Budget').focus(); await p.keyboard.press('ArrowLeft'); await p.click('.choices >> text=Done'); assert.equal(await p.textContent('.word >> nth=2'), '₹8 lakh')
  await p.click('.word >> nth=4'); await p.click('.choices >> text=only small creators'); await p.waitForTimeout(500); await p.screenshot({ path: `${out}/${name}-home-full.png`, fullPage: true })
  await p.click('text=Write my plan'); await p.waitForSelector('.memo'); assert(/wireless earbuds.*creators up to 1,00,000/.test(await p.textContent('.for')))
  for (const [t, w] of [['Compare five plans', '.styles'], ['Browse creators', '.people'], ['Check my guesses', '.proof'], ['See how it really', 'text=Here is what really happened']]) { await act('new plan'); await p.click(`.tile >> text=${t}`); await p.waitForSelector(w) }
  await act('new plan'); await p.click('#code'); await p.keyboard.type('k23'); await p.waitForSelector('.huge'); await p.click('[aria-label="Look up"]'); await p.waitForSelector('.sheet >> text=Creator'); await p.keyboard.press('Escape'); await p.waitForSelector('.sheet', { state: 'detached' }); await act('new plan')
  await p.waitForSelector('#goal'); await p.fill('#goal', 'sunscreen for college students'); await p.keyboard.press('Enter'); await p.waitForSelector('text=What is the budget')
  await p.fill('#goal', 'Launching a sunscreen for college students, ₹10 lakh'); await p.keyboard.press('Enter'); await p.waitForSelector('.picks'); await shot('Plan')
  const first = await codes(); assert(first.length)
  // words
  await say(`why not ${(await p.textContent('.two section p:last-child .code'))}?`); await shot('whynot')
  await say('cut to ₹6 lakh'); assert(/of your ₹6 lakh/.test(await p.textContent('h1')))
  let now = await codes(); await say(`remove ${now[0]}`); assert(!(await codes()).includes(now[0]))
  await p.click('.bar >> text=Undo'); await p.waitForFunction((c) => [...document.querySelectorAll('.who h3')].some((h) => h.textContent === c), now[0])
  // other views
  await tab('Options', '.styles li:nth-child(5)'); await p.waitForSelector('.curve'); await p.click('.ticks button:last-child'); await p.waitForSelector('text=Plan with')
  await p.locator('.curve').scrollIntoViewIfNeeded(); await shot('Options-curve')
  await p.click('.styles >> text=Use this >> nth=1'); await p.waitForSelector('.memo'); assert(/creators up to 1,00,000/.test(await p.textContent('.for')))
  await tab('Calendar', '.cal'); await tab('Proof', '.proof'); await p.evaluate(() => scrollTo(0, 700)); await shot('Proof-2')
  await tab('Creators', '.people tbody tr'); await p.selectOption('.filters select >> nth=3', 'views'); await p.selectOption('.filters select >> nth=2', 'clear'); await p.waitForTimeout(400)
  // a creator, and a real quote
  await p.click('.people .code >> nth=2'); await p.waitForSelector('.one-creator .quote'); await p.waitForTimeout(500); await shot('creator')
  await p.fill('#quote', '45,000'); await p.click('text=Use this price'); await p.waitForSelector('text=You entered ₹45,000'); await p.keyboard.press('Escape'); await p.waitForSelector('.sheet', { state: 'detached' })
  await p.click('.tabs >> text=Plan'); await p.waitForSelector('.memo')
  // controls
  await p.click('.bar >> text=Adjust'); await p.waitForSelector('.adjust'); await p.waitForTimeout(500); await shot('adjust')
  await p.locator('#Budget').focus(); for (let i = 0; i < 6; i++) await p.keyboard.press('ArrowRight'); await p.waitForFunction(() => /of your ₹(?!6 lakh)/.test(document.querySelector('h1').textContent))
  await p.click('.seg >> text=Any'); await p.waitForFunction(() => document.querySelector('.seg [aria-pressed=true]') && [...document.querySelectorAll('.seg button')].find((b) => b.textContent === 'Any').ariaPressed === 'true')
  await p.click('.adjust >> text=Most likes'); await p.waitForTimeout(400); assert(await p.isVisible('.rules'))
  await p.keyboard.press('Escape'); await p.waitForSelector('.sheet', { state: 'detached' }); await p.waitForFunction(() => /most likes/.test(document.querySelector('.for').textContent))
  // save, share, download, history
  await act('save'); await p.waitForSelector('text=Saved on this device'); await act('copy a link'); await p.waitForSelector('text=Link copied')
  const link = await p.evaluate(() => navigator.clipboard.readText())
  const down = p.waitForEvent('download'); await act('download'); await (await down).saveAs(`${out}/${name}.csv`)
  await act('versions'); await p.waitForSelector('.history'); await p.waitForTimeout(400); await shot('versions'); await p.click('.history li:first-child button'); await p.waitForFunction((n) => document.querySelectorAll('.pick').length === n, first.length)
  assert.deepEqual(await codes(), first)
  await p.click(name === 'desktop' ? '[aria-label="Use dark colours"]' : '.top [aria-label="Use dark colours"]'); await shot('dark')
  await p.click('.bar >> text=Approve'); await p.click('text=Fast-forward 3 months'); await p.waitForSelector('text=Here is what really happened'); await shot('real')
  await p.click('text=Start a new plan'); await p.waitForSelector('text=Your saved plans'); await shot('dark-home')
  const q = await x.newPage(); await q.goto(link); await q.waitForSelector('.picks'); assert(/most likes/.test(await q.textContent('.for')))
  assert.deepEqual(bad, [], name)
  console.log(name, 'ok')
}

// Every page move, caught half way, then checked to have cleaned up after itself.
async function moves(b) {
  const p = await b.newPage({ viewport: size.desktop, colorScheme: 'light' }), bad = [], slow = {}
  p.on('pageerror', (e) => bad.push(String(e)))
  const catchIt = async (n, go) => {
    await go(); await p.waitForSelector('.stage', { state: 'attached' })
    await p.evaluate(() => { const l = document.querySelector('.stage').getAnimations({ subtree: true }); const end = Math.max(...l.map((a) => a.effect.getComputedTiming().endTime)); l.forEach((a) => { a.pause(); a.currentTime = end * .5 }) })
    await p.screenshot({ path: `${out}/move-${n}.png` })
    await p.evaluate(() => document.querySelector('.stage').getAnimations({ subtree: true }).forEach((a) => a.play())); await p.waitForSelector('.stage', { state: 'detached', timeout: 4000 })
  }
  await p.goto(url); await p.waitForSelector('.huge')
  const y = await p.evaluate(() => { scrollTo(0, 150); return scrollY }); await catchIt('0-home-dark', () => p.evaluate(() => document.querySelector('[aria-label="Use dark colours"]').click())); assert.equal(await p.evaluate(() => scrollY), y, 'changing colours moved the page')
  await catchIt('0-home-light', () => p.evaluate(() => document.querySelector('[aria-label="Use light colours"]').click()))
  await catchIt('1-print', () => p.click('text=Write my plan'))
  for (const [i, t] of ['Options', 'Creators', 'Calendar', 'Proof', 'Plan'].entries()) { await catchIt(`${i + 2}-${t}`, () => p.click(`.tabs >> text=${t}`)); await p.waitForTimeout(250) }
  await catchIt('7-dark', () => p.click('[aria-label="Use dark colours"]')); await p.click('.bar >> text=Approve')
  await catchIt('8-clock', () => p.click('text=Fast-forward 3 months')); await catchIt('9-halves', () => p.click('text=Start a new plan'))
  assert.deepEqual(bad, []); console.log('moves ok')
}
;(async () => {
  const b = await chromium.launch({ executablePath: process.env.CHROME })
  const r = await Promise.allSettled([...Object.entries(size).map(([n, v]) => session(b, n, v)), moves(b)])
  await b.close(); r.filter((x) => x.reason).forEach((x) => console.error(String(x.reason.stack || x.reason).slice(0, 900))); process.exit(r.some((x) => x.reason) ? 1 : 0)
})()
