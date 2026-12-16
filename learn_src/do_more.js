// The six lessons added in step 6 (HANDOFF decision 137; docs/learn.md, "Lessons you do"): two datasets on one map (A8), the 3D view (A9), side by
// side and conditions (B7), regions and districts (B8), change over time (B9) and where a number comes from (C4). For each: the values its figure
// needs and the right answer of every question it asks, computed from the published data files with the map's own code where the map has code for it.
// learn_src/figures.js calls this and learn.py writes each lesson's part to site/js/learn_do_<id>_data.js. Nothing here is a typed answer: a number
// in this file is a wrong choice offered beside the right one; the registry (figures.more) gives the datasets, the sizes and the limits of the
// challenges. An answer that is a word and not a number stands behind a need() where the data or the map's own code can show it.
'use strict';
const fs = require('fs'), path = require('path');
const png8 = require('./png8.js');

module.exports = function (site, spec, X) {
  const { Classify, Palettes, Stats, names, hs, yr } = X;
  const need = (ok, what) => { if (!ok) throw new Error(what); };
  const distinct = (a, what) => { if (new Set(a).size !== a.length) throw new Error(`${what}: the choices are not all different (${a.join(', ')})`); return a; };
  const up = (p, q) => p - q, r1 = (v) => +v.toFixed(1), r2 = (v) => +v.toFixed(2), N = names.length, idx = names.map((_, i) => i);
  const J = (f) => JSON.parse(fs.readFileSync(path.join(site, 'data', f), 'utf8'));
  const V = Object.fromEntries(hs.vars.map(v => [v.key, v])), all = (k) => V[k].years[yr], series = (k) => { const a = all(k).slice(0, N); need(a.every(v => v != null), `${k}: a municipio has no value`); return a; };
  const G = Palettes.BIVARIATE.length, window5 = hs.notes.acs_windows[yr];
  // low, middle and high as the map cuts them when two datasets are shaded together (E.gridBreaks: quantiles of three, for the year shown)
  const thirds = (a) => { const br = Classify.make(a.slice().sort(up), { method: 'quantile', k: G }); return { cls: a.map(x => Classify.classOf(br, x, G)), lim: br.edges.slice(1, G) }; };

  // ---- A8 Two datasets on one map: the nine boxes, and the same municipios as points ----
  const pair = (() => {
    const R = spec.pair, a = series(R.a), b = series(R.b), A = thirds(a), B = thirds(b), box = idx.map(i => B.cls[i] * G + A.cls[i]);
    const n = Array.from({ length: G * G }, (_, k) => box.filter(x => x === k).length), r = r2(Stats.correlation(a, b, N).r), even = Math.round(N / (G * G));
    const full = n.indexOf(Math.max(...n)), hh = G * G - 1, hl = G - 1, lh = (G - 1) * G;   // high in both; high in the first alone; high in the second alone
    need(n.filter(x => x === n[full]).length === 1 && n.every(x => x > 0), 'lesson A8: two boxes are the fullest, or one is empty: the text must change');
    need(r < 0 && n[hl] + n[lh] > n[hh] + n[0] && [hl, lh].includes(full), 'lesson A8: the two datasets no longer run in opposite directions');
    // the same change in every municipio moves the limits with it, so no municipio changes box
    const moved = thirds(a.map(x => x + R.raise)).cls.filter((c, i) => c !== A.cls[i]).length;
    need(moved === 0, 'lesson A8: the same rise everywhere moves a municipio to another box');
    const counts = distinct([...new Set([n[0], n[hh], n[hl], n[lh]])].sort(up), 'lesson A8: On the real map');
    need(counts.length > 2, 'lesson A8: too few different counts to choose from');
    return {
      year: +yr, window: window5, names, a, b, box, n, r, grid: Palettes.BIVARIATE.flat(), side: G, lim: { a: A.lim, b: B.lim },
      guess: { answer: even, within: R.close }, goals: { full, both: hh },
      back: { answer: n[hh], options: counts },
      practice: { dots: { answer: r < 0 ? 'down' : 'up' }, raise: { by: R.raise, answer: moved === 0 ? 'none' : moved === N ? 'all' : 'some' } },
    };
  })();

  // ---- A9 The 3D view: the ground along one line from coast to coast, its true height, and the heat of its surface ----
  const relief = (() => {
    const R = spec.relief, P = JSON.parse(fs.readFileSync(path.join(__dirname, 'profile.json'), 'utf8')), z = P.z, km = (z.length - 1) * P.step_m / 1000;
    const heat = J('heat_surface.json'), img = png8(path.join(site, 'data', heat.image)), [w, s, e, n] = heat.bounds, st = heat.stored, my = (la) => Math.log(Math.tan(Math.PI / 4 + la * Math.PI / 360));
    need(img.w === heat.size[0] && img.h === heat.size[1], 'lesson A9: the heat image is not the size its file says');
    const c = Math.floor((P.lng - w) / (e - w) * img.w);
    const t = z.map((_, i) => {   // the cell of Surface heat each point of the line is in: its value, or none over water and where the satellite has none
      const la = P.lat0 + i * P.step_m / P.m_lat, r = Math.floor((my(n) - my(la)) / (my(n) - my(s)) * img.h), v = r >= 0 && r < img.h ? img.px[r * img.w + c] : 0;
      return v ? r1(st.low + (v - 1) / (st.steps - 1) * (st.high - st.low)) : null;
    });
    const top = z.indexOf(Math.max(...z)), have = t.filter(v => v != null);
    // the satellite may have no value on the peak itself, which is often under a cloud: the nearest point of the line that has one speaks for it
    const by = idx2(z).filter(i => t[i] != null).sort((p, q) => Math.abs(p - top) - Math.abs(q - top))[0];
    need(Math.abs(by - top) <= R.near && have.length > z.length * .95, 'lesson A9: the line has too few cells of Surface heat, or none by the peak');
    const hot = idx2(z).filter(i => t[i] != null && t[i] - t[by] >= R.hotter), near = idx2(z).filter(i => Math.abs(i - top) <= R.near);
    need(hot.length > 3 && hot.length < z.length / 3 && !hot.some(i => near.includes(i)), 'lesson A9: the second goal of the challenge cannot be reached, or most of the line reaches it');
    // the slider of the map's own 3D view: the exaggeration it opens with and the most it gives (site/3d.html)
    const x = /<input type="range" id="exag" min="([\d.]+)" max="([\d.]+)" step="([\d.]+)" value="([\d.]+)">/.exec(fs.readFileSync(path.join(site, '3d.html'), 'utf8'));
    need(top < z.length / 2, 'lesson A9: the highest ground of the line is not closer to the south coast');
    need(x && +x[1] === 1, 'lesson A9: the 3D view no longer has the slider the lesson describes');
    const [min, max, step, open] = x.slice(1).map(Number), true_cm = r1(z[top] / 1000 / km * R.page_cm);
    return {
      z, t, km, step_km: P.step_m / 1000, top, cool: t[by], colors: heat.scale.stops, lo: heat.scale.low, hi: heat.scale.high, summers: heat.summers, exag: { min, max, step, open },
      guess: { wide: R.page_cm, answer: true_cm, options: distinct([true_cm, true_cm * 5, true_cm * 12].map(r1), 'lesson A9: Guess first') },
      goals: { top: near, hot, hotter: R.hotter },
      back: { answer: open, options: distinct([min, open, max].sort(up), 'lesson A9: On the real map') },
      practice: { hill: { m: R.hill, times: R.times, answer: R.hill, options: distinct([R.hill / R.times, R.hill, R.hill * R.times], 'lesson A9: Practice 1') }, means: { answer: { terrain: 'ground', columns: 'number', heat: 'color' } } },
    };
  })();
  function idx2(a) { return a.map((_, i) => i); }

  // ---- B7 Side by side: three datasets, each with its own map, and where the conditions all hold ----
  const conditions = (() => {
    const R = spec.conditions, K = R.keys, vals = K.map(series), T3 = vals.map(thirds), pr = K.map(k => all(k)[N]);
    need(pr.every(v => v != null), 'lesson B7: a dataset has no value for Puerto Rico');
    const ok = (d, c, i) => (c === 'hi' ? T3[d].cls[i] === G - 1 : c === 'lo' ? T3[d].cls[i] === 0 : c === 'gt' ? vals[d][i] > pr[d] : vals[d][i] < pr[d]);   // as the map's own side by side tests them (sbsCondOk)
    const codes = ['hi', 'lo', 'gt', 'lt'], met = (cs) => idx.filter(i => cs.every((c, d) => !c || ok(d, c, i))).length;
    // every choice of three conditions, to make sure each goal can be reached and that one more condition never lets a municipio in
    let few = 0, none = 0;
    for (const a of codes) for (const b of codes) { const two = met([a, b, '']); for (const c of codes) { const m = met([a, b, c]); need(m <= two, 'lesson B7: one more condition let a municipio in'); if (m === 0) none++; else if (m <= R.few) few++; } }
    need(few > 1 && none > 1 && few + none < codes.length ** 3, 'lesson B7: a goal of the challenge cannot be reached, or any choice reaches one');
    const high = met(['hi', 'hi', 'hi']), third = T3[0].cls.filter(c => c === G - 1).length, above = met(['gt', 'gt', 'gt']);
    const k5 = Palettes.RAMPS.blue.length, cls = vals.map(a => { const br = Classify.make(a.slice().sort(up), { method: 'quantile', k: k5 }); return a.map(x => Classify.classOf(br, x, k5)); });
    // one municipio in the darkest class of two of the maps, with two different values
    const dark = idx.filter(i => cls[0][i] === k5 - 1 && cls[1][i] === k5 - 1).sort((p, q) => Math.abs(vals[0][q] - vals[1][q]) - Math.abs(vals[0][p] - vals[1][p]))[0];
    need(dark != null && vals[0][dark] !== vals[1][dark], 'lesson B7: no municipio is in the darkest class of the first two maps');
    return {
      window: window5, names, keys: K, d: R.d, vals, cls: cls.map(a => a.join('')), ramps: R.ramps.map(r => { need(Palettes.RAMPS[r], `lesson B7: no colors named ${r}`); return Palettes.RAMPS[r]; }), third: T3.map(x => x.cls.join('')), lim: T3.map(x => x.lim), pr, few: R.few,
      guess: { third, answer: high, options: distinct([0, high, third, third * 2].sort(up), 'lesson B7: Guess first') },
      back: { answer: above, options: distinct([...new Set([high, above, met(['gt', 'gt', '']), met(['gt', '', ''])])].sort(up), 'lesson B7: On the real map') },
      practice: { more: { answer: 'never' }, dark: { i: dark, answer: 'own' } },
    };
  })();

  // ---- B8 Regions and districts: the share of empty homes of a region, pooled, and each municipio beside it ----
  const regions = (() => {
    const R = spec.regions, u = series(R.part), t = series(R.whole), rate = series(R.rate), pr = all(R.rate)[N], list = J('geo/regions.json').regions, D = J('geo/districts.json').districts;
    const at = new Map(names.map((n, i) => [n, i])), pool = (ids) => r2(100 * ids.reduce((s, i) => s + u[i], 0) / ids.reduce((s, i) => s + t[i], 0));
    need(idx.every(i => Math.abs(rate[i] - 100 * u[i] / t[i]) < .02) && Math.abs(pr - 100 * all(R.part)[N] / all(R.whole)[N]) < .02, 'lesson B8: the published share is not the empty homes over all homes');
    const regs = list.map(g => { const ids = g.names.map(n => at.get(n)); need(ids.every(i => i != null), `lesson B8: ${g.id}: a municipio of the region is not on the map`); return { name: g.name, kind: g.kind, ids, v: pool(ids), u: ids.reduce((s, i) => s + u[i], 0), t: ids.reduce((s, i) => s + t[i], 0) }; });
    const low = [], high = [];   // [region, municipio]: below Puerto Rico and above its region; above Puerto Rico and below its region
    regs.forEach((g, k) => g.ids.forEach(i => { if (rate[i] < pr && rate[i] > g.v) low.push([k, i]); if (rate[i] > pr && rate[i] < g.v) high.push([k, i]); }));
    need(low.length > 1 && high.length > 1 && low.length + high.length < N / 2, 'lesson B8: a goal of the challenge cannot be reached, or too many municipios reach it');
    const tour = regs.filter(g => g.kind === 'tourism').sort((p, q) => q.v - p.v), start = regs.findIndex(g => g.kind === 'tourism' && low.some(([k]) => regs[k] === g));
    need(tour[0].v > tour[1].v, 'lesson B8: two tourism regions have the same highest share');
    const E = R.example, pooled = r1(100 * (E.empty[0] + E.empty[1]) / (E.homes[0] + E.homes[1])), each = E.homes.map((h, i) => r1(100 * E.empty[i] / h)), plain = r1((each[0] + each[1]) / 2);
    need(pooled !== plain, 'lesson B8: the worked example gives the plain average');
    // an area is made of whole municipios when none of its parts counts by a share of its residents (districts.json, w)
    const whole = (kind) => { const a = D.filter(d => d.kind === kind); need(a.length, `lesson B8: no ${kind} districts`); return a.every(d => d.w.every(w => w === 1)) ? 'whole' : 'split'; };
    const kinds = { tourism: 'whole', senate: whole('senate'), house: whole('house') };
    need(new Set(Object.values(kinds)).size === 2, 'lesson B8: every kind of area is made of whole municipios, or none is');
    return {
      window: window5, names, rate, pr, regs, start, ramp: R.colors, goals: { low, high },
      guess: { answer: high.length ? 'no' : 'yes', i: high[0][1], k: high[0][0] },
      back: { answer: list.find(g => g.name.en === tour[0].name.en).name.en, options: [tour[0], tour[1], tour[tour.length - 1]].map(g => ({ name: g.name, v: g.v })).sort((p, q) => (p.name.en < q.name.en ? -1 : 1)) },
      practice: { pool: { ...E, each, plain, answer: pooled, within: R.close }, kinds: { answer: kinds } },
    };
  })();

  // ---- B9 Change over time: one measure each year, and the average of the five years that end in it ----
  const years = (() => {
    const R = spec.years, es = J('economy_series.json'), v = es.vars.find(x => x.key === R.key), ys = Object.keys(v.years).map(Number).sort(up), W = R.window;
    need(es.geo.names.length === N + 1 && names.every((n, i) => es.geo.names[i] === n), 'lesson B9: the economy file has other places, or in another order');
    need(ys.every((y, k) => y === ys[0] + k) && ys.every(y => v.years[y].every(x => x != null)), 'lesson B9: a year or a value is missing');
    const jobs = es.geo.names.map((_, i) => ys.map(y => v.years[y][i])), avg = jobs.map(a => a.map((_, k) => (k < W - 1 ? null : a.slice(k - W + 1, k + 1).reduce((s, x) => s + x, 0) / W)));
    const ch = (a, k) => r1(100 * (a[k] / a[k - 1] - 1)), both = [];   // the year fell by R.fall % or more while the average of five years rose
    for (let i = 0; i <= N; i++) for (let k = W; k < ys.length; k++) if (ch(jobs[i], k) <= -R.fall && avg[i][k] > avg[i][k - 1]) both.push([i, ys[k]]);
    need(both.length > 3 && both.length < (N + 1) * (ys.length - W) / 8, 'lesson B9: the second goal of the challenge cannot be reached, or too many reach it');
    const g = ys.indexOf(R.event), year = ch(jobs[N], g), mean = ch(avg[N], g);
    need(year < 0 && mean < 0 && Math.abs(mean) < Math.abs(year) / 2, 'lesson B9: the year of the question no longer falls by much more than its average');
    // the survey's windows, and the years the map can show for two datasets at once: "Latest" is the last year both have (ws_map.js tlLatest)
    const wins = hs.notes.acs_windows, last = +yr, apart = last - W, share = (a, b) => Math.max(0, W - Math.abs(a - b));
    need(share(last, apart) === 0 && share(last, apart + 1) === 1 && wins[apart] && wins[last - 1], 'lesson B9: the survey\'s windows are not five years long');
    const other = Object.keys(V[R.with].years).map(Number), both2 = ys.filter(y => other.includes(y)), latest = Math.max(...both2);
    need(latest < Math.max(...ys, ...other), 'lesson B9: the two datasets end in the same year: the question on the real map must change');
    return {
      years: ys, window: W, names: es.geo.names, jobs, pr: N, start: [ys.length - 1, ys.length - 2], fall: R.fall, goals: { both },
      guess: { year: R.event, fell: year, answer: mean, options: distinct([year, mean, -mean].sort(up), 'lesson B9: Guess first') },
      back: { answer: latest, ends: [Math.max(...ys), Math.max(...other)], options: distinct([...new Set([latest - 1, latest, Math.max(...ys)])], 'lesson B9: On the real map') },
      practice: { apart: { of: wins[last], answer: wins[apart], options: distinct([wins[last - 1], wins[apart + 1], wins[apart]], 'lesson B9: Practice 1') }, shock: { answer: W, within: 0 } },
    };
  })();

  // ---- C4 Where a number comes from: the parts of a caption, and what a license asks for ----
  const source = (() => {
    const R = spec.source, S = JSON.parse(fs.readFileSync(path.join(__dirname, '..', 'dictionary_src', 'sources.json'), 'utf8')), heat = J('heat_surface.json');
    const free = (l) => /^US Government work|public domain/i.test(l);   // no copyright: a credit is good practice, and not a condition of the license
    const sets = R.sets.map(([key, id]) => { const s = S[id]; need(s && s.licence && s.licence_url && s.publisher, `lesson C4: ${id} has no license, address or publisher in the list of sources`); return { key, name: s.name.replace(/ — /g, ': '), licence: s.licence, url: s.licence_url, free: free(s.licence) }; });
    need(sets.some(s => s.free) && sets.filter(s => !s.free).length === 1, 'lesson C4: exactly one of the datasets has a license that asks for a credit');
    const must = sets.find(s => !s.free); need(/attribution|credit/i.test(JSON.stringify(S[R.sets.find(x => x[0] === must.key)[1]])), 'lesson C4: the source does not say that it asks for a credit');
    const period = { poverty: window5, heat: heat.summers.join('-') }; need(sets.every(s => s.key === must.key || period[s.key]), 'lesson C4: a dataset has no period');
    // the same measure in two windows of the survey: two numbers, and both are right
    const wins = Object.keys(hs.notes.acs_windows).map(Number).sort(up), a = wins[0], b = wins[wins.length - 1], va = V.poverty_pct.years[a][N], vb = V.poverty_pct.years[b][N];
    need(Math.abs(va - vb) > 1 && b - a >= 5, 'lesson C4: the two poverty rates of the question are too close, or share years');
    return {
      sets, period, parts: R.parts, check: R.check, asks: must.key,
      guess: { a: { w: hs.notes.acs_windows[a], v: r1(va) }, b: { w: hs.notes.acs_windows[b], v: r1(vb) }, answer: 'when' },
      back: { answer: 'poverty', options: sets.map(s => s.key) },
      practice: { tells: { answer: { period: 'old', licence: 'may', source: 'who' } }, publish: { answer: must.free ? 'free' : 'credit' } },
    };
  })();

  return { pair, relief, conditions, regions, years, source };
};
