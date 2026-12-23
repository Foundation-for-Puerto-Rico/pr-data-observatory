/* The beach water layer of core/facilities.js with DRNA's notices beside the past samples (beach_notices.py, docs/beach-notices.md).
   A point the newest notice does not name is never called safe, an old notice is called old, and a row the build could not place is not attached to a point.
     node --test tests/facilities_beach.test.js */
const test = require('node:test');
const assert = require('node:assert');
const fs = require('fs');
const path = require('path');

const F = require('../site/js/core/facilities.js');
const DATA = path.join(__dirname, '..', 'site', 'data');
const load = (f) => JSON.parse(fs.readFileSync(path.join(DATA, f), 'utf8'));
const D = load('beach_water.geojson'), N = load('beach_notices.json');
const point = (wqp) => D.features.find(f => f.properties.wqp === wqp).properties;
const pop = (p, extra) => F.popup('beachwater', p, { ...D, ...extra });

test('the layer reads the notices from a small file the first time it is shown', () => {
  assert.deepStrictEqual(F.GAUGE.beachwater, { file: 'data/beach_notices.json', into: 'notices' });
});

test('a point the newest notice names: the notice, its date and the days sampled', () => {
  const top = N.notices[0], b = top.beaches.find(x => x.wqp);
  const html = pop(point(b.wqp), { notices: N, today: top.posted });
  assert.match(html, /DRNA notice of [^<]+: not suitable for bathers/);
  if (top.sampled) assert.match(html, /samples of /);
  assert.doesNotMatch(html, /days old/);
  assert.match(html, /href="https:\/\/www\.drna\.pr\.gov\/cat\/programas-y-proyectos\/monitoria-de-playas\/notificaciones-ambientales\/"/);
  assert.match(html, /Last sample:/, 'the past samples stay in the pop-up');
});

test('a point the newest notice does not name is not called safe', () => {
  const top = N.notices[0], named = new Set(top.beaches.map(b => b.wqp)), f = D.features.find(x => !named.has(x.properties.wqp));
  const html = pop(f.properties, { notices: N, today: top.posted });
  assert.match(html, /does not name this beach\. That does not show the water is safe/);
  assert.doesNotMatch(html, /not suitable for bathers/);
  assert.doesNotMatch(html.replace(/does not show the water is safe/g, ''), /\bsafe\b|suitable|apta/i);
});

test('a notice more than 14 days old is called old, with its age', () => {
  const top = N.notices[0], p = point(top.beaches.find(x => x.wqp).wqp);
  const day = (n) => new Date(Date.parse(top.posted + 'T12:00:00Z') + n * 864e5).toISOString().slice(0, 10);
  assert.doesNotMatch(pop(p, { notices: N, today: day(14) }), /days old/);
  assert.match(pop(p, { notices: N, today: day(15) }), /That notice is 15 days old\. Look for a newer one/);
  assert.match(pop(p, { notices: N, today: day(200) }), /That notice is 200 days old/);
});

test('how many of the notices in the file named the point', () => {
  const p = point('PR_BEACH_WQX-RW-22'), k = N.notices.filter(n => n.beaches.some(b => b.wqp === p.wqp)).length;
  assert.ok(pop(p, { notices: N, today: N.notices[0].posted }).includes(`Named in ${k} of the last ${N.notices.length} notices`));
});

test('a row the build could not place is not attached to a point', () => {
  const p = point('PR_BEACH_WQX-RW-30');
  const one = { page: N.page, notices: [{ id: 1, posted: '2026-10-16', sampled: ['2026-10-13'], beaches: [{ station: 'RW-30', name: 'Playa Cabullón', municipio: 'Ponce', geoid: null, wqp: null, differs: 'municipio' }] }] };
  const html = pop(p, { notices: one, today: '2026-10-16' });
  assert.match(html, /does not name this beach/);
  assert.ok(html.includes('Named in 0 of the last 1 notices'));
});

test('a notice that every beach was suitable is shown as DRNA\'s statement about the days sampled, with its age', () => {
  const clear = { page: N.page, notices: [{ id: 265, posted: '2026-08-19', sampled: ['2026-08-17'], finding: 'all_suitable', beaches: [] }, ...N.notices.filter(n => n.posted < '2026-08-19')] };
  const p = D.features[0].properties, html = pop(p, { notices: clear, today: '2026-08-20' });
  assert.match(html, /DRNA notice of [^<]+: the beaches of the program were suitable for bathers/);
  assert.match(html, /samples of /);
  assert.match(html, /That is DRNA's statement about the days sampled\. The water can change after a sample\./);
  assert.doesNotMatch(html, /does not name this beach|not suitable for bathers|is safe/);
  assert.match(pop(p, { notices: clear, today: '2026-09-30' }), /That notice is 42 days old\. Look for a newer one/);
});

test('without the notices the pop-up shows the past samples and the link to DRNA', () => {
  const p = D.features[0].properties;
  for (const extra of [{}, { notices: null }, { notices: { notices: [] } }]) {
    const html = pop(p, extra);
    assert.match(html, /A record of past samples, not a notice about the water today\./);
    assert.match(html, /Current notices \(DRNA\)/);
    assert.doesNotMatch(html, /does not name this beach|not suitable/);
  }
});

test('live() hands the notices to the layer, and a failed read leaves the pop-up as it was', async () => {
  const keep = global.fetch, d = { ...D };
  try {
    global.fetch = async () => { throw new Error('offline'); };
    await F.live('beachwater', d);
    assert.strictEqual(d.notices, null);
    global.fetch = async (u) => { assert.strictEqual(u, 'data/beach_notices.json'); return { ok: true, json: async () => N }; };
    d.liveAt = 0;
    await F.live('beachwater', d);
    assert.strictEqual(d.notices, N);
    assert.match(F.noteText('beachwater', d, ''), /DRNA's newest notice in this copy/);
  } finally { global.fetch = keep; }
});
