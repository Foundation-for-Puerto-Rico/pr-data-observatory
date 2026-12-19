// Run against the local site with CDP_PORT set to a headless Chrome port.
const assert = require('node:assert/strict');
const { openPage } = require('./cdp.js');
(async () => {
  for (const lang of ['en', 'es']) for (const width of [1400, 390]) {
    const p = await openPage(`${process.argv[2] || 'http://127.0.0.1:8047'}/gii.html?lang=${lang}`, { width, height: 900, noCache: true });
    try {
      assert(await p.waitFor("document.querySelectorAll('.gp-benchmark').length === 10", 30000));
      const result = await p.eval(`(() => {
        const cards = [...document.querySelectorAll('.gp-benchmark')];
        return {
          coverage: [...document.querySelectorAll('#giiCoverage meter')].map(m => [m.value, m.max]),
          first: cards[0].textContent,
          conclusion: document.querySelector('#conclusion h2').textContent,
          overflow: document.documentElement.scrollWidth > innerWidth,
          links: cards.every(c => document.querySelector(c.querySelector('a').getAttribute('href'))),
          finite: cards.every(c => !/NaN|undefined/.test(c.innerHTML))
        };
      })()`);
      assert.equal(result.coverage.length, 7);
      assert.equal(result.coverage.reduce((n, r) => n + r[0], 0), 16);
      assert.equal(result.coverage.reduce((n, r) => n + r[1], 0), 80);
      // The latest WGI value is for 2025, but its comparison must visibly use 2024.
      assert(result.first.includes('2024') && !result.first.includes('2025'));
      assert(result.first.includes('104/140'));
      assert.equal(result.conclusion, lang === 'es' ? 'Conclusión' : 'Conclusion');
      assert(!result.overflow && result.links && result.finite);
      await p.eval("document.querySelector('.gp-benchmark a').click()");
      assert(await p.waitFor("document.querySelector('#i-1-1-2').open", 3000));
      console.log(`PASS ${lang} ${width}: coverage, comparison year, links, conclusion, layout`);
    } finally { await p.close(); }
  }
})().then(() => process.exit(0)).catch(e => { console.error(e); process.exit(1); });
