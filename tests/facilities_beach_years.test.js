/* The beach water pop-up of core/facilities.js gives each point's count for every year since 2020 (beach_water.py, by_year; docs/beach-water.md).
   A year with no sample at the point is not listed, and is never shown as 0.
     node --test tests/facilities_beach_years.test.js */
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');

const F = require('../site/js/core/facilities.js');
const D = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'site', 'data', 'beach_water.geojson'), 'utf8'));

test('every year of the point is in the pop-up, as the file has it', () => {
  for (const f of D.features) {
    const p = f.properties, html = F.popup('beachwater', p, D);
    assert.ok(p.by_year.length, p.name);
    assert.match(html, /Samples above 70, by year/);
    for (const y of p.by_year) assert.ok(html.includes(`${y.year}: ${y.above} of ${y.results}`), `${p.name} ${y.year}`);
    assert.match(html, /A year with fewer samples was sampled less\. Fewer results above the value in that year do not show that the water was cleaner\./);
  }
});

test('a year with no sample is not listed, and a point with no yearly counts has no line', () => {
  const p = { ...D.features[0].properties, by_year: [{ year: 2021, results: 4, above: 1 }, { year: 2023, results: null, above: null }] };
  const html = F.popup('beachwater', p, D);
  assert.ok(html.includes('2021: 1 of 4'));
  assert.doesNotMatch(html, /2020:|2022:|2023:/);
  assert.doesNotMatch(F.popup('beachwater', { ...p, by_year: undefined }, D), /by year/);
});
