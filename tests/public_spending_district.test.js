// The Public spending page's My legislative district section (public_spending_district.js; HANDOFF decision 127, step 4): a pick is read only in its
// two forms, the estimated share is the part from split municipios, and the module and its Spanish load when the section comes near, not with the page.
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');
const ROOT = path.join(__dirname, '..');
globalThis.window = globalThis;
require('../site/js/public_spending_district.js');

const D = { house: [{ n: 5, v: [10, 0, 4, 8], exact: [4, 0, 4, 0] }], senate: [{ n: 1, v: [1, 1, 1, 1], exact: [1, 1, 1, 1] }] };

test('find: only rd-N and sd-N of a district in the file', () => {
  assert.strictEqual(PSDist.find(D, 'rd-5').r.n, 5); assert.strictEqual(PSDist.find(D, 'rd-5').kind, 'h');
  assert.strictEqual(PSDist.find(D, 'sd-1').kind, 's');
  for (const v of ['', null, 'rd-6', 'sd-9', 'rd-5x', 'x-rd-5', 'RD-5']) assert.strictEqual(PSDist.find(D, v), null, String(v));
});

test('est: the share of a figure that comes from split municipios; none when the district has no money', () => {
  const r = D.house[0];
  assert.strictEqual(PSDist.est(r, 0), 0.6); assert.strictEqual(PSDist.est(r, 1), null);
  assert.strictEqual(PSDist.est(r, 2), 0); assert.strictEqual(PSDist.est(r, 3), 1);
});

test('the section is on the page and its module loads when it comes near, with its Spanish module and data on use', () => {
  const html = fs.readFileSync(path.join(ROOT, 'site/public-spending.html'), 'utf8');
  const js = fs.readFileSync(path.join(ROOT, 'site/js/public_spending.js'), 'utf8');
  for (const id of ['district', 'psDist']) assert.ok(html.includes(`id="${id}"`), id);
  assert.ok(html.includes('href="#district"') && !html.includes('public_spending_district.js'));
  assert.ok(/public_spending_district\.js\?v=\d+/.test(js) && js.includes("I18N.load('district')") && js.includes('IntersectionObserver'));
  assert.ok(/\[rs\]d-\\d\{1,2\}/.test(js), 'the address keeps pd= only in its two forms');
  const routes = JSON.parse(fs.readFileSync(path.join(ROOT, 'dictionary_src/routes.json'), 'utf8')).routes.publicspending;
  assert.ok(!routes.deferred.includes('js/public_spending_district.js') && routes.on_use.includes('spending_district.json'));
  const pages = JSON.parse(fs.readFileSync(path.join(ROOT, 'i18n_src/pages.json'), 'utf8'));
  assert.deepStrictEqual(pages.pages.publicspending.modules.district.scripts, ['public_spending_district.js']);
});

test('the module links each legislator only through the official page and e-mail in the file, and never shows a party', () => {
  const mod = fs.readFileSync(path.join(ROOT, 'site/js/public_spending_district.js'), 'utf8');
  assert.ok(mod.includes('mailto:') && mod.includes("rel=\"noopener\""));
  assert.ok(!/party|partido/i.test(mod));
  assert.ok(mod.includes('index.html#l=districts&rg='), 'links the map layer framed on the district');
  assert.ok(mod.includes('profile.html?district='), 'links every dataset added up for the district');
});
