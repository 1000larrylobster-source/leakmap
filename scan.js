// Exposure scanner: headless Chromium visits each reseller's people-search page and reports
// whether the subject is LISTED. Reads a JSON job on stdin (no PII baked in this committed file):
//   { "names":[...], "first","last","city","state", "brokers":[{name,search_url}] }
// Emits one JSON result array on stdout. Never submits anything — pure read.
const { chromium } = require('playwright');

function fill(tmpl, v) {
  return tmpl
    .replaceAll('{first}', encodeURIComponent(v.first))
    .replaceAll('{last}', encodeURIComponent(v.last))
    .replaceAll('{city}', encodeURIComponent(v.city))
    .replaceAll('{state}', encodeURIComponent(v.state))
    .replaceAll('{firstlow}', v.first.toLowerCase())
    .replaceAll('{lastlow}', v.last.toLowerCase());
}

const CHALLENGE = /(unusual traffic|captcha|are you a robot|access denied|datadome|verify you are human|enable javascript|cf-browser-verification|px-captcha)/i;

(async () => {
  const job = JSON.parse(require('fs').readFileSync(0, 'utf8'));
  const browser = await chromium.launch({ args: ['--no-sandbox'] });
  const ctx = await browser.newContext({
    userAgent: 'Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36',
    viewport: { width: 1280, height: 900 },
    locale: 'en-US',
  });
  const results = [];
  for (const b of job.brokers) {
    if (!b.search_url) { results.push({ name: b.name, status: 'NO_PUBLIC_SEARCH' }); continue; }
    const url = fill(b.search_url, job);
    const page = await ctx.newPage();
    let status = 'CLEAR', detail = '';
    try {
      const resp = await page.goto(url, { waitUntil: 'domcontentloaded', timeout: 20000 });
      await page.waitForTimeout(2500);
      const code = resp ? resp.status() : 0;
      const body = (await page.evaluate(() => document.body ? document.body.innerText : '')) || '';
      const low = body.toLowerCase();
      if (code === 403 || code === 429 || CHALLENGE.test(low)) {
        status = 'BLOCKED'; detail = 'anti-bot/challenge (code ' + code + ')';
      } else {
        const nameHit = job.names.some(n => low.includes(n.toLowerCase())) || low.includes((job.first + ' ' + job.last).toLowerCase());
        const locHit = low.includes(job.city.toLowerCase()) || low.includes((', ' + job.state).toLowerCase());
        if (nameHit && locHit) { status = 'LISTED'; detail = 'name + location present'; }
        else if (nameHit) { status = 'POSSIBLE'; detail = 'name present, location unconfirmed'; }
        else if (low.length < 200) { status = 'BLOCKED'; detail = 'empty/thin page (likely JS wall)'; }
        else { status = 'CLEAR'; detail = 'page loaded, no match'; }
      }
    } catch (e) {
      status = 'BLOCKED'; detail = String(e.message).slice(0, 60);
    }
    await page.close();
    results.push({ name: b.name, status, detail, url });
  }
  await browser.close();
  process.stdout.write(JSON.stringify(results));
})();
