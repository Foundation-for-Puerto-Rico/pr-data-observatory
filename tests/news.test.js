// The municipal news pilot, December 1 to 23, 2026 (site/js/core/news.js, site/js/news.js, municipal_news.py; docs/municipal-news-pilot.md):
//  - every story is listed under real municipios, by the Observatory's five-digit codes; a story of several municipios is one record;
//  - what a review or a rule left out is not in the published file;
//  - the dates are publication days in Puerto Rico, closed at both ends; the presets end on the pilot's last day;
//  - an overview cites only stories of the exact selection, alike in both languages, and a saved overview is never used for a narrower selection;
//  - a missing translation is said, not hidden; a link is http or https; the address cannot name a prototype key;
//  - the pages load the news on first use, not in their HTML.
// Run: node --test tests/news.test.js
const test = require('node:test');
const assert = require('node:assert');
const fs = require('node:fs');
const path = require('node:path');

const ROOT = path.join(__dirname, '..');
const read = (f) => fs.readFileSync(path.join(ROOT, f), 'utf8').replace(/\r\n/g, '\n');
const N = require(path.join(ROOT, 'site', 'js', 'core', 'news.js'));
const doc = JSON.parse(read('site/data/municipal_news_pilot.json'));
// The review reports and the frozen inputs hold every collected headline, with the ones left out as sensitive. They are kept out of the public
// repository, so the checks that need them run only where they are (docs/municipal-news-pilot.md).
const HAVE = fs.existsSync(path.join(ROOT, 'news_src/pilot-2026-12/reports/decisions.json'));
const decisions = HAVE ? JSON.parse(read('news_src/pilot-2026-12/reports/decisions.json')) : null;
const munis = JSON.parse(read('site/data/municipios.geojson')).features;
const st = (o) => N.read(o || {});
const ids = (sel) => sel.list.map(r => r.id);
const busiest = Object.keys(doc.by_municipio).sort((a, b) => doc.by_municipio[b].length - doc.by_municipio[a].length)[0];

test('the file lists the 78 municipios by their codes, and every association names a story it holds', () => {
  const geoids = Object.keys(doc.by_municipio);
  assert.strictEqual(geoids.length, 78);
  assert.ok(geoids.every(g => /^72\d{3}$/.test(g)));
  const map = new Set(munis.map(f => String(f.properties.geoid || f.properties.GEOID || f.properties.id)));
  if (!map.has('undefined')) assert.deepStrictEqual(geoids.filter(g => !map.has(g)), []);
  for (const g of geoids) for (const a of doc.by_municipio[g]) { assert.ok(doc.stories[a.id], a.id); assert.ok(['occurred_here', 'affects'].includes(a.relation)); assert.ok(a.confidence >= 0.6); assert.ok(a.why.length); }
  const used = new Set(geoids.flatMap(g => doc.by_municipio[g].map(a => a.id)));
  assert.deepStrictEqual(Object.keys(doc.stories).filter(i => !used.has(i)), [], 'a story with no municipio');
});

test('a story of several municipios is one record, listed under each', () => {
  const count = {};
  for (const g of Object.keys(doc.by_municipio)) for (const a of doc.by_municipio[g]) (count[a.id] = count[a.id] || []).push(g);
  const multi = Object.entries(count).filter(([, g]) => g.length > 1);
  assert.ok(multi.length > 0, 'the pilot has stories of several municipios');
  const [id, gs] = multi[0];
  for (const g of gs) assert.strictEqual(N.select(doc, g, st()).list.find(r => r.id === id).s, doc.stories[id]);
});

test('what was excluded or left for review is not published, and false matches are not listed', { skip: !HAVE && 'the review reports are not in this checkout' }, () => {
  const out = decisions.filter(d => d.bucket !== 'eligible');
  assert.ok(out.length > 500);
  assert.deepStrictEqual(out.filter(d => doc.stories[d.id]).map(d => d.id), []);
  for (const d of decisions) for (const p of d.places) if (!p.shown) assert.ok(!(doc.by_municipio[p.geoid] || []).some(a => a.id === d.id), `${d.id} under ${p.name}`);
  const adj = decisions.filter(d => /las adjuntas/i.test(d.title));
  assert.ok(adj.length > 0);
  for (const d of adj) assert.ok(!doc.by_municipio['72001'].some(a => a.id === d.id), '"Las Adjuntas" is not the municipio of Adjuntas');
  assert.ok(decisions.some(d => d.places.some(p => p.relation === 'mentions' && !p.shown)), 'a name that is only mentioned is kept out');
});

test('every source link is kept and is http or https', () => {
  for (const s of Object.values(doc.stories)) { assert.ok(N.link(s.url), s.url); assert.ok(['publisher', 'google_news_redirect'].includes(s.route)); assert.strictEqual(s.resolved_url, null); assert.strictEqual(s.evidence, 'headline'); assert.strictEqual(s.excerpt, null); for (const a of s.also) assert.ok(N.link(a.url)); }
  assert.strictEqual(N.link('javascript:alert(1)'), null);
  assert.strictEqual(N.link('https://example.org/a b'), null);
  assert.strictEqual(N.link(null), null);
});

test('dates are publication days in Puerto Rico, closed at both ends', () => {
  assert.deepStrictEqual(doc.presets, { all: ['2026-12-01', '2026-12-23'], last14: ['2026-12-10', '2026-12-23'], last7: ['2026-12-17', '2026-12-23'] });
  for (const s of Object.values(doc.stories)) {
    const local = new Date(new Date(s.published).getTime() - 4 * 3600e3).toISOString().slice(0, 10);   // Puerto Rico is UTC-4 all year
    assert.strictEqual(s.day, local);
    assert.ok(s.day >= doc.window.start && s.day <= doc.window.end);
  }
  const all = N.select(doc, busiest, st());
  const days = [...new Set(all.list.map(r => r.s.day))].sort();
  const d = days[Math.floor(days.length / 2)];
  const one = N.select(doc, busiest, st({ nw: d + '_' + d }));
  assert.ok(one.list.length > 0 && one.list.every(r => r.s.day === d));
  assert.strictEqual(one.list.length, all.list.filter(r => r.s.day === d).length);
  const two = N.select(doc, busiest, st({ nw: days[0] + '_' + d }));
  assert.strictEqual(two.list.length, all.list.filter(r => r.s.day >= days[0] && r.s.day <= d).length);
  const wide = N.select(doc, busiest, st({ nw: '2026-11-01_2027-01-31' }));
  assert.deepStrictEqual([wide.from, wide.to], ['2026-12-01', '2026-12-23']);
  assert.strictEqual(wide.list.length, all.list.length);
  for (const bad of ['2026-12-10_2026-12-05', '2026-02-30_2026-12-05', 'yesterday', '__proto__', '2026-12-05']) assert.strictEqual(st({ nw: bad }).w, 'all', bad);
  const l7 = N.select(doc, busiest, st({ nw: 'last7' }));
  assert.ok(l7.list.every(r => r.s.day >= '2026-12-15'));
  for (let i = 1; i < all.list.length; i++) assert.ok(all.list[i - 1].s.published >= all.list[i].s.published, 'newest first');
});

test('the address round-trips, and a hostile value names nothing', () => {
  for (const p of [{}, { nw: 'last7' }, { nw: '2026-12-03_2026-12-09', nt: 'tourism' }, { nl: 'Viejo San Juan' }]) assert.deepStrictEqual(N.read(N.write(N.read(p))), N.read(p));
  assert.deepStrictEqual(N.write(st()), { nw: null, nt: null, nl: null });
  const s = st({ nt: 'constructor', nl: 'x'.repeat(200) });
  assert.strictEqual(s.loc, null);
  assert.strictEqual(N.select(doc, busiest, s).topic, null);
  assert.strictEqual(N.select(doc, 'constructor', st()).total, 0);
  assert.strictEqual(N.select(doc, '__proto__', st()).total, 0);
  assert.match(N.profileHref('72127', st({ nw: 'last7', nt: 'tourism' })), /^profile\.html\?area=72127&nw=last7&nt=tourism#news$/);
});

test('no coverage is an empty selection, not an error', () => {
  const none = Object.keys(doc.by_municipio).filter(g => !doc.by_municipio[g].length);
  assert.ok(none.length > 0, 'some municipios have no eligible story');
  const sel = N.select(doc, none[0], st());
  assert.strictEqual(sel.total, 0);
  assert.strictEqual(N.overview(doc, none[0], st(), 'en', sel), null);
  const sparse = Object.keys(doc.by_municipio).find(g => doc.by_municipio[g].length === 1);
  assert.ok(sparse);
  const ov = N.overview(doc, sparse, st(), 'es', N.select(doc, sparse, st()));
  assert.ok(ov && ov.evidence.length === 1);
});

test('an overview cites only the exact selection, alike in both languages', () => {
  let ai = 0;
  for (const g of Object.keys(doc.by_municipio)) for (const w of N.PRESETS) {
    const s = st({ nw: w }), sel = N.select(doc, g, s), list = ids(sel);
    const en = N.overview(doc, g, s, 'en', sel), es = N.overview(doc, g, s, 'es', sel);
    if (!list.length) { assert.strictEqual(en, null); continue; }
    assert.strictEqual(en.kind, es.kind);
    for (const ov of [en, es]) for (const p of [...ov.sentences, ...ov.highlights]) { assert.ok(p.cite.length > 0, 'a part with no source'); assert.ok(p.cite.every(c => list.includes(c)), `${g} ${w}: a citation outside the selection`); assert.ok(p.text.trim()); }
    assert.deepStrictEqual(en.sentences.map(p => p.cite), es.sentences.map(p => p.cite));
    assert.deepStrictEqual(en.highlights.map(p => p.cite), es.highlights.map(p => p.cite));
    assert.ok(en.highlights.length <= 3);
    if (en.kind === 'ai') { ai++; assert.deepStrictEqual(doc.overviews[g][w].evidence.slice().sort(), list.slice().sort()); }
  }
  assert.ok(ai > 100, `saved AI overviews in use: ${ai}`);
});

test('a saved overview is never used for a narrower selection', () => {
  const s0 = st(), all = N.select(doc, busiest, s0);
  assert.strictEqual(N.overview(doc, busiest, s0, 'en', all).kind, 'ai');
  const [topic] = all.topics[0];
  for (const p of [{ nt: topic }, { nw: '2026-12-02_2026-12-20' }, { nw: 'last7', nt: topic }]) {
    const s = st(p), sel = N.select(doc, busiest, s), ov = N.overview(doc, busiest, s, 'en', sel);
    assert.strictEqual(ov.kind, 'highlights');
    assert.ok(ov.highlights.every(h => h.cite.every(c => ids(sel).includes(c))));
    assert.notStrictEqual(N.key(doc, busiest, s, 'en', ids(sel)), N.key(doc, busiest, s0, 'en', ids(all)));
  }
  assert.notStrictEqual(N.key(doc, busiest, s0, 'en', ids(all)), N.key(doc, busiest, s0, 'es', ids(all)));
  const stale = JSON.parse(JSON.stringify(doc)); stale.overviews[busiest].all.evidence.pop();   // the stories changed since the overview was written
  assert.strictEqual(N.overview(stale, busiest, s0, 'en', N.select(stale, busiest, s0)).kind, 'highlights');
});

test('several outlets on one development are one item, with every source kept', () => {
  const dev = {};
  for (const [id, s] of Object.entries(doc.stories)) if (s.development) (dev[s.development] = dev[s.development] || []).push(id);
  const many = Object.values(dev).filter(v => v.length > 1);
  assert.ok(many.length > 0);
  const g = Object.keys(doc.by_municipio).find(k => many[0].every(id => doc.by_municipio[k].some(a => a.id === id)));
  assert.ok(g);
  const sel = N.select(doc, g, st()), groups = N.developments(sel.list), grp = groups.find(x => x.rows.some(r => r.id === many[0][0]));
  assert.strictEqual(grp.rows.length, many[0].length);
  assert.strictEqual(groups.reduce((n, x) => n + x.rows.length, 0), sel.list.length);
  assert.strictEqual(new Set(grp.outlets).size, grp.outlets.length);
});

test('headlines keep their original, and a missing translation is said', () => {
  let tr = 0;
  for (const s of Object.values(doc.stories)) {
    assert.ok(['es', 'en'].includes(s.lang));
    assert.deepStrictEqual(N.headline(s, s.lang), { text: s.title, lang: s.lang, original: true, missing: false });
    const other = s.lang === 'es' ? 'en' : 'es', h = N.headline(s, other);
    assert.strictEqual(s.title_tr[s.lang], s.title);
    if (!h.missing) { tr++; assert.strictEqual(h.original, false); assert.ok(h.text.trim()); }
  }
  assert.strictEqual(tr, Object.keys(doc.stories).length, 'every headline of the pilot has its translation');
  const h = N.headline({ title: 'Titular', lang: 'es', title_tr: { es: 'Titular', en: null } }, 'en');
  assert.deepStrictEqual(h, { text: 'Titular', lang: 'es', original: true, missing: true });
});

test('a location is a name the headline gives, inside a municipio the story is listed under; no coordinates', () => {
  let n = 0;
  for (const [id, s] of Object.entries(doc.stories)) {
    assert.ok(!('lat' in s) && !('lng' in s) && !('point' in s));
    assert.strictEqual(s.event_date, null);
    if (!s.location) continue;
    n++;
    assert.ok(doc.by_municipio[s.location.geoid].some(a => a.id === id));
    assert.ok(!('lat' in s.location) && !('lng' in s.location));
    const sel = N.select(doc, s.location.geoid, st({ nl: s.location.name.toUpperCase() }));
    assert.ok(sel.list.some(r => r.id === id), 'the location filter finds it, whatever the case');
  }
  assert.ok(n > 0);
});

test('the pages load the news on first use, and escape what the file holds', () => {
  for (const page of ['site/index.html', 'site/profile.html']) assert.ok(!/news\.(js|css)/.test(read(page)), page + ' has no news script or style in its HTML');
  assert.match(read('site/js/app.js'), /I18N\.load\('news'\)/);
  assert.match(read('site/js/profile.js'), /I18N\.load\('news'\)/);
  assert.match(read('site/profile.html'), /id="news"/);
  const ui = read('site/js/news.js');
  assert.ok(!/innerHTML\s*=\s*[^`'"]*\b(s|r\.s)\.title\b/.test(ui));
  assert.ok(ui.includes('rel="noopener noreferrer"'));
  assert.ok(!/<iframe/i.test(ui), 'no publisher page is embedded');
  assert.ok(!/api\.anthropic|x-api-key|apikey/i.test(ui + read('site/js/core/news.js')), 'no model call from the browser');
});

// ── investment announcements: candidates read from headlines (municipal_news.py investments(), docs/municipal-news-pilot.md) ──
const INV = doc.investments, invReview = HAVE ? JSON.parse(read('news_src/pilot-2026-12/ai/investments_review.json')).records : null;

test('every investment announcement is a candidate with a real link, a headline the review saw, and municipios by their codes', () => {
  assert.ok(INV && INV.records.length > 100);
  assert.strictEqual(INV.status, 'candidate');
  assert.strictEqual(INV.evidence_level, 'headline');
  const ids = new Set();
  for (const r of INV.records) {
    assert.ok(!ids.has(r.id), r.id); ids.add(r.id);
    assert.strictEqual(r.status, 'candidate');
    assert.ok(N.link(r.url), r.id);
    assert.ok(N.validDay(r.day) && r.day >= INV.window.start && r.day <= INV.window.end, r.id);
    if (invReview) { assert.ok(invReview[r.id] && invReview[r.id].keep === true && !invReview[r.id].same_as, r.id); assert.strictEqual(invReview[r.id].source_title, r.title); }
    assert.ok(r.geoids.every(g => doc.geoids.includes(g)), r.id);
    assert.ok(['private', 'public_funds'].includes(r.kind));
    assert.ok(Array.isArray(r.amount_text) && Array.isArray(r.jobs));
    for (const a of r.also) assert.ok(N.link(a.url) && a.outlet && a.title, r.id);
    assert.ok(r.outlets >= 1 + r.also.length && !r.also.some(a => a.outlet === r.outlet) && new Set(r.also.map(a => a.outlet)).size === r.also.length, r.id);
  }
  assert.deepStrictEqual(INV.records.map(r => r.day), INV.records.map(r => r.day).sort().reverse());
  assert.strictEqual(INV.counts.announcements, INV.records.length);
  assert.strictEqual(INV.counts.naming_a_municipio, INV.records.filter(r => r.geoids.length).length);
});

test('the file holds no confirmed figure and no total of the amounts', () => {
  const text = JSON.stringify(INV);
  for (const word of ['confirmed_', 'amount_usd', 'total_usd', 'sum_usd', 'company_guess']) assert.ok(!text.includes(word), word);
  for (const [id, r] of Object.entries(invReview || {})) if (!r.keep || r.same_as) assert.ok(!INV.records.some(x => x.id === id), id);
});

test('a municipio gets the announcements that name it; those that name no municipio are apart, and counted for none', () => {
  const g = INV.records.find(r => r.geoids.length === 1).geoids[0], inv = N.investments(doc, g);
  assert.ok(inv.here.length && inv.here.every(r => r.geoids.includes(g)));
  assert.ok(inv.island.length && inv.island.every(r => r.geoids.length === 0));
  assert.deepStrictEqual(inv.island, N.investments(doc, '72001').island);
  const other = INV.records.find(r => r.geoids.length && !r.geoids.includes(g));
  assert.ok(!inv.here.includes(other) && !inv.island.includes(other));
  const none = doc.geoids.find(x => !INV.records.some(r => r.geoids.includes(x)));
  assert.deepStrictEqual(N.investments(doc, none).here, []);
  assert.strictEqual(N.investments({}, g), null);
  assert.strictEqual(N.investments({ investments: { window: INV.window, records: [{ ...INV.records[0], url: 'javascript:alert(1)' }, { ...INV.records[1], status: 'confirmed' }] } }, g).total, 0);
});

test('the two figures reported for one company stay two rows, and the wider one is flagged as covering other places', () => {
  const jj = INV.records.filter(r => /Johnson & Johnson/.test(r.title));
  assert.strictEqual(jj.length, 2);
  assert.ok(jj.some(r => r.outside && /California/.test(r.title)));
});

test('the page says the announcements are candidates and never adds amounts', () => {
  const js = read('site/js/news.js');
  for (const s of ['Candidates, not confirmed', 'the amounts are not added up', 'Amount in the headline: {amount}', 'The amount may cover places outside Puerto Rico', 'Outlets report different amounts', 'This does not mean no one invested here.'])
    assert.ok(js.includes(s), s);
  assert.ok(!/amount_usd|reduce\(/.test(js.slice(js.indexOf('investment announcements: candidates'), js.indexOf('// ── drawing ──'))));
});
