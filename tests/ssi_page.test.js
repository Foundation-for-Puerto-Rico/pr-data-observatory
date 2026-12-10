// Tests for site/js/ssi_page.js (the page SSI and Puerto Rico; HANDOFF decision 128; docs/ssi.md).
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');

global.window = undefined;
require(path.join(__dirname, '..', 'site', 'js', 'ssi_page.js'));
const P = globalThis.SSIPage;
const D = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'ssi_gap.json'), 'utf8'));

test('rows: objects from the columns, sorted as asked, ties by name', () => {
  const d = { columns: ['id', 'name', 'usd'], rows: [['72001', 'Adjuntas', 5], ['72003', 'Aguada', 9], ['72005', 'Aguadilla', 5]] };
  assert.deepStrictEqual(P.rows(d, ['usd', -1]).map(r => r.name), ['Aguada', 'Adjuntas', 'Aguadilla']);
  assert.deepStrictEqual(P.rows(d, ['name', -1]).map(r => r.name), ['Aguadilla', 'Aguada', 'Adjuntas']);
  assert.deepStrictEqual(P.rows(d, ['usd', 1]).map(r => r.name), ['Adjuntas', 'Aguadilla', 'Aguada']);
});

test('reliability: the words of the Observatory mark', () => {
  assert.strictEqual(P.reliability(0), 'reliable');
  assert.strictEqual(P.reliability(1), 'less reliable');
  assert.strictEqual(P.reliability(null), 'no margin published');
});

test('the published file: 78 municipios, every column the page reads', () => {
  const R = P.rows(D);
  assert.strictEqual(R.length, 78);
  for (const k of ['id', 'name', 'usd', 'per_res', 'usd10', 'usd_b', 'kids', 'kids_moe', 'kids_lr']) assert.ok(R.every(r => k in r), k);
  assert.ok(P.MEASURES.every(([k]) => k in R[0]));
});
