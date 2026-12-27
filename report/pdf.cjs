// node report/pdf.cjs <playwright-core path> <chrome path>
const { chromium } = require(process.argv[2]), path = require('path')
;(async () => { const b = await chromium.launch({ executablePath: process.argv[3] }), p = await b.newPage()
  await p.goto('file://' + path.join(__dirname, 'report.html')); await p.evaluate(() => document.fonts.ready)
  await p.pdf({ path: path.join(__dirname, 'Munshi-report.pdf'), preferCSSPageSize: true, printBackground: true }); await b.close() })()
