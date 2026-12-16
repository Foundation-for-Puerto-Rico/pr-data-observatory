/* PR Data Observatory: the Workflows area (workflows.html; docs/workspace.md). A workflow is a short list of steps with a result at each one:

     source    a set of places (a published file of points)
     filter    keep the rows where a column compares with a value
     within    mark the places that lie inside the outlines of an area file (flood zones, protected areas, watersheds…)
     group     count them by municipio, and add up a column
     output    the table, to download, or to show on the map

   Everything runs in the browser on the published files; nothing is uploaded. The sources are not listed by hand: they are the files of points in
   data/registry.json (registry.py), so a new one appears on its own. The areas are the outline files below that the registry holds.
   A workflow counts places whose point lies inside an outline. It does not know a building's height, whether it flooded, or where its users live.
   The examples (EXAMPLES; HANDOFF decision 138) are ready-made workflows, each marked "Example": a click, or workflows.html#example=<id>, opens one and
   runs it. Saving one keeps the visitor's own copy. NAMES gives words to the columns and codes of a file whose own are short codes. */
(function () {
  'use strict';
  const el = (id) => document.getElementById(id);
  const icon = (n) => `<span class="ms-icon" aria-hidden="true">${esc(n)}</span>`;
  const store = { get(k, d) { try { const v = localStorage.getItem(k); return v == null ? d : JSON.parse(v); } catch (e) { return d; } }, set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch (e) { return false; } } };
  const flat = (s) => norm(String(s == null ? '' : s));
  // Outline files a place can be tested against: [id, label, file, which features, the name of the one a place falls in]. Listed only when the registry holds the file.
  const AREAS = () => [
    ['flood:sfha', T('The FEMA 1% flood area (A and V zones)'), 'flood.geojson', (p) => p.SFHA_TF === 'T', (p) => p.FLD_ZONE || ''],
    ['flood:all', T('The FEMA 1% or 0.2% flood area'), 'flood.geojson', (p) => p.FLD_ZONE !== 'X' || /0\.2/.test(p.ZONE_SUBTY || ''), (p) => p.FLD_ZONE + (p.ZONE_SUBTY ? ' ' + p.ZONE_SUBTY : '')],
    ['protected', T('A protected area'), 'protected.geojson', () => true, (p) => p.Unit_Nm || ''],
    ['watersheds', T('A watershed (names it)'), 'watersheds.geojson', () => true, (p) => p.name || ''],
    ['comunidades', T('A Comunidad Especial (names it)'), 'comunidades.geojson', () => true, (p) => p.nombre || ''],
    ['oz', T('An Opportunity Zone tract'), 'oz_tracts.geojson', () => true, (p) => p.g || ''],
  ];
  const OPS = () => ({ source: T('Source: a set of places'), filter: T('Keep the rows where'), within: T('Mark the ones that lie inside'), group: T('Summarize by municipio'), output: T('Output: a table to download') });
  const HELP = () => ({ source: T('The set of places that the next steps work on.'), filter: T('Keeps the places whose column matches the value. The others leave the list.'), within: T('Tests the point of each place against the outlines of an area and marks it as inside or not. No place leaves the list.'), group: T('Counts the places of each municipio. It can also add up one column.'), output: T('Names the table, so that you can download it.') });
  // Words for the columns and codes of a file whose own are short codes (transport_inventories.py): column -> [name, { code: name } or null, the column's name in a
  // download when its values can be added up]. A file that is not here shows its columns as they are, and offers every column of numbers to add up.
  const NAMES = () => ({ 'bridges.geojson': { name: [T('Road carried')], x: [T('Feature crossed')], sn: [T('Structure number')], c: [T('Condition'), { G: T('Good'), F: T('Fair'), P: T('Poor'), T: T('Tunnel') }], lr: [T('Lowest rating, 0 to 9')], y: [T('Year built')], yr: [T('Year rebuilt')],
    a: [T('Daily traffic, vehicles a day'), null, 'daily_traffic_vehicles_a_day'], ay: [T('Year of the traffic count')], t: [T('Trucks, percent')], d: [T('Detour, km')], l: [T('Length, meters'), null, 'length_m'], i: [T('Last inspection')], w: [T('Owner')], s: [T('Scour critical')],
    o: [T('Status'), { A: T('Open'), P: T('Posted for load'), B: T('Should be posted for load'), E: T('Open with temporary support'), D: T('Open with temporary support'), K: T('Closed') }] } });
  // What a column's figures say and do not say, shown with a result that used it. g: the source file (its notes hold the years of the traffic counts).
  const CAVEATS = (g) => ({ 'bridges.geojson': { c: T("Poor is the Federal Highway Administration's class for a bridge whose lowest rating is 4 or less, of 9. It does not mean unsafe: an unsafe bridge is closed."),
    a: T('Daily traffic adds the vehicles that cross each bridge on an average day. A vehicle that crosses two bridges is counted twice.') + (g && g.notes && g.notes.adt_years ? ' ' + T('The counts were taken in different years, from {a} to {b}.', { a: g.notes.adt_years[0], b: g.notes.adt_years[1] }) : '') } });
  // The examples. Each is offered when the registry holds its file of places.
  const EXAMPLES = () => [
    { id: 'bridges', file: 'bridges.geojson', topic: T('Transportation'), name: T('Bridges in poor condition, by municipio'), ask: T('Which municipios have the most bridges in poor condition, and how much traffic crosses them?'),
      steps: [{ op: 'source', ref: 'bridges.geojson' }, { op: 'filter', field: 'c', cmp: '=', value: 'P' }, { op: 'group', sum: 'a' }, { op: 'output', name: T('Bridges in poor condition, by municipio') }] },
    { id: 'schools', file: 'public_schools.geojson', topic: T('Education and hazards'), name: T('Public schools in the 1% flood zone'), ask: T('How many public schools, and how many of their students, are in the 1% flood area of each municipio?'),
      steps: [{ op: 'source', ref: 'public_schools.geojson' }, { op: 'within', area: 'flood:sfha' }, { op: 'group', sum: 'students' }, { op: 'output', name: T('Schools in the flood zone') }] },
  ].filter(x => S.sources.some(s => s.file === x.file));
  const S = { reg: [], sources: [], areas: [], muni: null, files: new Map(), W: null, results: [], running: false, run: 0, notes: [] };
  const names = () => (S.W && NAMES()[(S.W.steps[0] || {}).ref]) || {};   // the words for the columns of the workflow's source
  const colName = (c, N) => (N[c] ? N[c][0] + ' (' + c + ')' : c), codeName = (c, v, N) => (N[c] && N[c][1] && N[c][1][v] ? N[c][1][v] : v);
  const file = (f) => { if (!S.files.has(f)) S.files.set(f, fetchJson('data/' + f).catch(e => { S.files.delete(f); throw e; })); return S.files.get(f); };

  // ── Geometry: is a point inside an outline? (even-odd rule on each ring; a hole takes the point out) ──
  const inRing = (x, y, r) => { let c = false; for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const xi = r[i][0], yi = r[i][1], xj = r[j][0], yj = r[j][1]; if ((yi > y) !== (yj > y) && x < (xj - xi) * (y - yi) / (yj - yi) + xi) c = !c; } return c; };
  const inPoly = (x, y, poly) => inRing(x, y, poly[0]) && !poly.slice(1).some(h => inRing(x, y, h));
  function index(features) {
    const out = [];
    features.forEach(f => { const g = f.geometry; if (!g) return; const polys = g.type === 'Polygon' ? [g.coordinates] : g.type === 'MultiPolygon' ? g.coordinates : []; polys.forEach(poly => { let x0 = Infinity, y0 = Infinity, x1 = -Infinity, y1 = -Infinity; poly[0].forEach(c => { if (c[0] < x0) x0 = c[0]; if (c[0] > x1) x1 = c[0]; if (c[1] < y0) y0 = c[1]; if (c[1] > y1) y1 = c[1]; }); out.push({ b: [x0, y0, x1, y1], poly, p: f.properties || {} }); }); });
    return out;
  }
  const hit = (ix, x, y) => ix.find(o => x >= o.b[0] && x <= o.b[2] && y >= o.b[1] && y <= o.b[3] && inPoly(x, y, o.poly)) || null;
  /** Meters from a point to the nearest edge of the outlines within `m` meters of it (Infinity when none is that near): a place this close to an edge can fall on either side. */
  function edge(ix, x, y, m) {
    const dx = m / (111320 * Math.cos(y * Math.PI / 180)), dy = m / 110540; let best = Infinity;
    ix.forEach(o => { if (x < o.b[0] - dx || x > o.b[2] + dx || y < o.b[1] - dy || y > o.b[3] + dy) return;
      o.poly.forEach(r => { for (let i = 0, j = r.length - 1; i < r.length; j = i++) { const ax = (r[j][0] - x) / dx * m, ay = (r[j][1] - y) / dy * m, bx = (r[i][0] - x) / dx * m, by = (r[i][1] - y) / dy * m, vx = bx - ax, vy = by - ay, t = Math.max(0, Math.min(1, -(ax * vx + ay * vy) / ((vx * vx + vy * vy) || 1))), d = Math.hypot(ax + t * vx, ay + t * vy); if (d < best) best = d; } }); });
    return best <= m ? best : Infinity;
  }
  const muniOf = (x, y) => { const h = S.muni ? hit(S.muni, x, y) : null; return h ? h.p.GEOID : null; };
  const has = (id) => (S.muni && S.muni.some(m => m.p.GEOID === id) ? id : null);
  const muniName = (id) => { const o = S.muni && S.muni.find(m => m.p.GEOID === id); return o ? o.p.municipality : id; };
  const numFields = (rows) => { const c = {}; rows.slice(0, 200).forEach(r => Object.entries(r.p).forEach(([k, v]) => { if (v !== '' && v != null && typeof v !== 'object' && isFinite(+v) && !/^(geoid|nces|usgs|sn|id|lat|lon|lng|zip)$/i.test(k)) c[k] = (c[k] || 0) + 1; })); return Object.keys(c).filter(k => c[k] > Math.min(rows.length, 200) * 0.4); };

  // ── Running ─────────────────────────────────────────────────────────────────
  /** Run the steps in order. Each gives { rows | table, text } or { error }; a step after an error does not run. A run started later replaces an earlier one still loading. */
  async function run() {
    const mine = ++S.run; S.running = true; S.results = []; render(); let rows = null, table = null, src = null; const results = [], used = [], cols = [], N = names();
    for (const stp of S.W.steps) {
      let res;
      try {
        if (stp.op === 'source') {
          const def = S.sources.find(s => s.file === stp.ref); if (!def) throw new Error(T('Choose a set of places.')); used.push(def.file);
          const g = src = await file(def.file), fs = (g.features || []).filter(f => f.geometry && f.geometry.type === 'Point');
          if (!fs.length) throw new Error(T('This file has no points to count.'));
          rows = fs.map(f => ({ x: f.geometry.coordinates[0], y: f.geometry.coordinates[1], p: f.properties || {}, g: has((f.properties || {}).geoid) || muniOf(f.geometry.coordinates[0], f.geometry.coordinates[1]) })); table = null;   // the municipio the source gives the place (its geoid), else the one its point falls in
          res = { rows, text: T('{n} places: {name}.', { n: fmt(rows.length), name: def.title }) };
        } else if (!rows && stp.op !== 'output') throw new Error(T('This step needs places. Put a source step before it.'));
        else if (stp.op === 'filter') {
          const f = stp.field, v = stp.value, n = parseFloat(v), cmp = stp.cmp || '=';
          if (!f) throw new Error(T('Choose a column.')); if (v == null || v === '') throw new Error(T('Write the value to compare with.'));
          if ((cmp === '>' || cmp === '<') && !isFinite(n)) throw new Error(T('"Greater than" and "less than" need a number.')); cols.push(f);
          const before = rows.length, val = (r) => (f === 'inside' ? (r.inside ? 'yes' : 'no') : f === 'zone' ? r.zone : r.p[f]);
          rows = rows.filter(r => { const x = val(r); return cmp === '>' ? +x > n : cmp === '<' ? +x < n : cmp === 'has' ? flat(x).includes(flat(v)) : flat(x) === flat(v); });
          res = { rows, text: T('{n} of {m} places kept.', { n: fmt(rows.length), m: fmt(before) }) };
        } else if (stp.op === 'within') {
          const a = S.areas.find(x => x[0] === stp.area); if (!a) throw new Error(T('Choose the areas.')); used.push(a[2]);
          const g = await file(a[2]), ix = index((g.features || []).filter(f => a[3](f.properties || {}))); let n = 0; const near = [];
          rows = rows.map(r => { const h = hit(ix, r.x, r.y); if (h) n++; if (edge(ix, r.x, r.y, 5) <= 5) near.push(String(r.p.name || r.p.NAME || '?')); return Object.assign({}, r, { inside: !!h, zone: h ? String(a[4](h.p)) : '' }); });
          res = { rows, text: T('{n} of {m} places lie inside: {area} ({k} outlines tested). Each place got two new columns, "inside" and "zone".', { n: fmt(n), m: fmt(rows.length), area: a[1], k: fmt(ix.length) })
            + (near.length ? ' ' + Tn(near.length, '{n} place stands within 5 m of an edge, closer than either file can be trusted: {names}.', '{n} places stand within 5 m of an edge, closer than either file can be trusted: {names}.', { names: near.slice(0, 8).join('; ') + (near.length > 8 ? '…' : '') }) : '') };
        } else if (stp.op === 'group') {
          const by = {}, fld = stp.sum || null, marked = rows.length > 0 && 'inside' in rows[0]; if (fld) cols.push(fld);
          rows.forEach(r => { if (!r.g) return; const o = by[r.g] || (by[r.g] = { n: 0, n_in: 0, sum: 0, sum_in: 0 }); o.n++; const v = fld ? +r.p[fld] : 0, ok = fld && isFinite(v); if (ok) o.sum += v; if (r.inside) { o.n_in++; if (ok) o.sum_in += v; } });
          table = { by, fld, label: fld && N[fld] ? N[fld][0] : fld, csv: fld && N[fld] && N[fld][2] || fld, marked, lost: rows.filter(r => !r.g).length, from: [...used, 'municipios.geojson'] };
          const tot = Object.values(by).reduce((p, o) => ({ n: p.n + o.n, n_in: p.n_in + o.n_in, sum: p.sum + o.sum, sum_in: p.sum_in + o.sum_in }), { n: 0, n_in: 0, sum: 0, sum_in: 0 });
          res = { table, tot, text: Tn(Object.keys(by).length, '{n} municipio has at least one place.', '{n} municipios have at least one place.') + ' ' + T('In all: {n} places.', { n: fmt(tot.n) }) + (marked ? ' ' + T('{n} inside.', { n: fmt(tot.n_in) }) : '')
            + (fld ? ' ' + T('{column}: {sum}.', { column: table.label, sum: fmt(tot.sum) }) + (marked ? ' ' + T('{sum} of it at the places inside.', { sum: fmt(tot.sum_in) }) : '') : '') + (table.lost ? ' ' + Tn(table.lost, '{n} place in no municipio was left out.', '{n} places in no municipio were left out.') : '') };
        } else if (stp.op === 'output') {
          if (!table) throw new Error(T('An output needs a summary by municipio before it.')); if (!(stp.name || '').trim()) throw new Error(T('Give the output a name.'));
          res = { out: table, text: T('The table is ready to download.') };
        }
      } catch (e) { res = { error: e.message || String(e) }; }
      if (mine !== S.run) return;   // a newer run took over while a file was loading
      results.push(res); if (res.error) break;
    }
    const cv = CAVEATS(src)[(S.W.steps[0] || {}).ref] || {}; S.notes = [...new Set(cols)].map(c => cv[c]).filter(Boolean);
    S.results = results; S.running = false; render();
  }
  /** Run a workflow without the page: the map does, for the workflow a link carries (js/flow_map.js). Gives the table and its name, or throws the failing step's own sentence. */
  async function compute(W) {
    await load(); S.W = W; await run();
    const last = S.results[S.results.length - 1];
    if (!last || last.error) throw new Error((last && last.error) || T('The workflow has no steps.'));
    if (!last.out) throw new Error(T('The workflow does not end with an output step.'));
    return { table: last.out, name: (W.steps[W.steps.length - 1].name || W.name) };
  }
  /** The table as figures by municipio, for the map: one variable for each column. Every municipio gets a figure: one with no such place has 0, which is a true count of the file and not a gap. */
  function variables(t, W) {
    const src = S.sources.find(s => s.file === (W.steps.find(x => x.op === 'source') || {}).ref), area = S.areas.find(a => a[0] === (W.steps.filter(x => x.op === 'within').pop() || {}).area);
    const ids = [...new Set(S.muni.map(m => m.p.GEOID))], col = (f) => Object.fromEntries(ids.map(id => [id, t.by[id] ? f(t.by[id]) : 0]));
    const vars = [{ id: 'n', what: T('places'), by: col(o => o.n) }];
    if (t.marked) vars.push({ id: 'in', what: T('places inside: {area}', { area: area ? area[1] : '' }), by: col(o => o.n_in) });
    if (t.fld) vars.push({ id: 'sum', what: t.fld, by: col(o => o.sum) });
    if (t.fld && t.marked) vars.push({ id: 'sumin', what: T('{column} at the places inside', { column: t.fld }), by: col(o => o.sum_in) });
    return { source: src ? src.title.split(/,| \(/)[0] : '', files: t.from.slice(), vars, filtered: W.steps.some(x => x.op === 'filter') };
  }
  // A workflow as the text a link carries (wfo=), and back. Only the steps and the names: none of the result, which the opening browser counts again from the
  // published files. fromToken gives null for anything that is not a workflow of this page: an unknown step, too many steps, text that is not this format.
  const STEP_KEYS = { source: ['ref'], filter: ['field', 'cmp', 'value'], within: ['area'], group: ['sum'], output: ['name'] };
  const b64 = (s) => btoa(unescape(encodeURIComponent(s))).replace(/\+/g, '-').replace(/\//g, '_').replace(/=+$/, '');
  const unb64 = (s) => decodeURIComponent(escape(atob(s.replace(/-/g, '+').replace(/_/g, '/'))));
  const tidy = (st) => { const o = { op: st.op }; STEP_KEYS[st.op].forEach(k => { if (st[k] != null && st[k] !== '') o[k] = String(st[k]).slice(0, 120); }); return o; };
  function toToken(W) { return b64(JSON.stringify({ n: String(W.name || '').slice(0, 80), s: W.steps.filter(st => STEP_KEYS[st.op]).map(tidy) })); }
  function fromToken(t) {
    try {
      if (typeof t !== 'string' || t.length > 4000 || !/^[A-Za-z0-9_-]+$/.test(t)) return null;
      const o = JSON.parse(unb64(t)); if (!o || !Array.isArray(o.s) || !o.s.length || o.s.length > 12 || o.s.some(st => !st || !STEP_KEYS[st.op])) return null;
      return { id: 'link', name: String(o.n || '').slice(0, 80), steps: o.s.map(tidy) };
    } catch (e) { return null; }
  }
  /** The engine's key of one column of a workflow's result: the same link gives the same key, so the layer of a link finds its dataset. */
  const keyOf = (token, id) => 'flow_' + [...(token + '|' + id)].reduce((a, c) => (a * 31 + c.charCodeAt(0)) >>> 0, 7).toString(36);
  /** The address that shades the result on the map: the first column a reader wants (the places inside, when the workflow marks them), and the workflow. */
  const canLink = () => typeof btoa === 'function' && typeof location !== 'undefined';   // a page has both; a script that runs the workflows outside a page (learn.py) has neither, and gets no link
  function mapHref(W, t) { const tok = toToken(W); return 'index.html' + location.search + '#e=' + keyOf(tok, t.marked ? 'in' : 'n') + '.f.value&wfo=' + tok; }   // the counts as counted, not per 1,000 residents
  const csvCell = (v) => { const s = String(v == null ? '' : v); return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s; };
  const slug = (s) => norm(s).replace(/[^a-z0-9]+/g, '-').replace(/^-|-$/g, '').slice(0, 50) || 'workflow';
  function plainCsv(t, name) {
    const head = ['geoid', 'municipio', 'places'].concat(t.marked ? ['places_inside'] : [], t.fld ? [t.csv || t.fld] : [], t.fld && t.marked ? [(t.csv || t.fld) + '_at_places_inside'] : []);
    const rows = Object.entries(t.by).sort((a, b) => muniName(a[0]).localeCompare(muniName(b[0]))).map(([id, o]) => [id, muniName(id), o.n].concat(t.marked ? [o.n_in] : [], t.fld ? [o.sum] : [], t.fld && t.marked ? [o.sum_in] : []));
    saveFile({ name: slug(name) + '.csv', rows: [head, ...rows], from: t.from });
  }
  /** The same table in the file form the map reads (docs/scenarios.md, "Model outputs"): open it on the map under Tools, Scenarios, "Add a model output". The map labels it as computed, not observed. */
  function mapCsv(t, name) {
    const yr = new Date().getFullYear(), v = (s) => (name + ' ' + s).replace(/[^A-Za-z0-9_ .\-]/g, ' ').replace(/\s+/g, ' ').trim().slice(0, 60);
    const lines = ['# model_name: ' + name.replace(/[\r\n#]/g, ' ').slice(0, 100), '# model_version: 1', '# run_id: ' + new Date().toISOString().slice(0, 10), '# date: ' + new Date().toISOString().slice(0, 10), '# assumptions_url: https://observatory.foundationpr.org/workflows.html', '# licence: as the source files', '# contact_label: PR Data Observatory workflow', 'geography_key,geography_level,period,variable,value,unit'];
    Object.entries(t.by).forEach(([id, o]) => { lines.push([id, 'municipio', yr, v('places'), o.n, 'places'].map(csvCell).join(',')); if (t.marked) lines.push([id, 'municipio', yr, v('places inside'), o.n_in, 'places'].map(csvCell).join(',')); if (t.fld) lines.push([id, 'municipio', yr, v((t.csv || t.fld).replace(/_/g, ' ')), o.sum, ''].map(csvCell).join(',')); });
    saveFile({ name: slug(name) + '-for-the-map.csv', text: lines.join('\n') + '\n', from: t.from });
  }

  // ── Drawing ─────────────────────────────────────────────────────────────────
  const opt = (list, cur) => list.map(([v, l]) => `<option value="${esc(v)}"${v === cur ? ' selected' : ''}>${esc(l)}</option>`).join('');
  function stepCard(stp, i) {
    const r = S.results[i], prev = S.results.slice(0, i).reverse().find(x => x && x.rows), prevRows = prev ? prev.rows : null, ops = OPS(), N = names();
    let ctl = '';
    if (stp.op === 'source') ctl = `<select data-wf="ref" data-i="${i}" aria-label="${esc(T('Places'))}">${opt(S.sources.map(s => [s.file, s.title]), stp.ref)}</select>`;
    else if (stp.op === 'filter') { const cols = prevRows && prevRows.length ? Object.keys(prevRows[0].p).concat('inside' in prevRows[0] ? ['inside', 'zone'] : []) : (stp.field ? [stp.field] : []);
      ctl = `<select data-wf="field" data-i="${i}" aria-label="${esc(T('Column'))}"><option value="">${esc(T('(column)'))}</option>${opt(cols.map(c => [c, colName(c, N)]), stp.field)}</select><select data-wf="cmp" data-i="${i}" aria-label="${esc(T('Comparison'))}">${opt([['=', T('is')], ['>', T('is greater than')], ['<', T('is less than')], ['has', T('contains')]], stp.cmp || '=')}</select>${(N[stp.field] || [])[1] ? `<select data-wf="value" data-i="${i}" aria-label="${esc(T('Value'))}"><option value="">${esc(T('(value)'))}</option>${opt(Object.entries(N[stp.field][1]).map(([v, l]) => [v, l + ' (' + v + ')']), stp.value)}</select>` : `<input type="text" data-wf="value" data-i="${i}" value="${esc(stp.value || '')}" aria-label="${esc(T('Value'))}">`}`; }
    else if (stp.op === 'within') ctl = `<select data-wf="area" data-i="${i}" aria-label="${esc(T('Areas'))}">${opt(S.areas.map(a => [a[0], a[1]]), stp.area)}</select>`;
    else if (stp.op === 'group') ctl = `<label>${esc(T('and add up'))} <select data-wf="sum" data-i="${i}"><option value="">${esc(T('(nothing: count only)'))}</option>${opt((prevRows ? numFields(prevRows).filter(c => !Object.keys(N).length || (N[c] || [])[2]) : stp.sum ? [stp.sum] : []).map(c => [c, colName(c, N)]), stp.sum)}</select></label>`;
    else ctl = `<input type="text" data-wf="name" data-i="${i}" value="${esc(stp.name || '')}" aria-label="${esc(T('Name of the output'))}">`;
    let look = '';
    if (r && r.rows && r.rows.length) { const cols = Object.keys(r.rows[0].p).filter(c => typeof r.rows[0].p[c] !== 'object').slice(0, 5).concat('inside' in r.rows[0] ? ['inside', 'zone'] : []);
      look = `<details><summary>${esc(T('Look at the first rows'))}</summary><div class="ws-tblwrap"><table class="ws-tbl"><thead><tr>${cols.map(c => `<th scope="col">${esc(colName(c, N))}</th>`).join('')}</tr></thead><tbody>${r.rows.slice(0, 6).map(x => `<tr>${cols.map(c => `<td>${esc(String(c === 'inside' ? (x.inside ? T('yes') : T('no')) : c === 'zone' ? x.zone : x.p[c] == null ? '' : codeName(c, x.p[c], N)).slice(0, 34))}</td>`).join('')}</tr>`).join('')}</tbody></table></div></details>`; }
    else if (r && r.table) { const t = r.table, top = Object.entries(t.by).sort((a, b) => (b[1].n_in - a[1].n_in) || (b[1].n - a[1].n)).slice(0, 8);
      look = `<details open><summary>${esc(T('The municipios with the most'))}</summary><div class="ws-tblwrap"><table class="ws-tbl"><thead><tr><th scope="col">${esc(T('Municipio'))}</th><th scope="col" class="num">${esc(T('Places'))}</th>${t.marked ? `<th scope="col" class="num">${esc(T('Inside'))}</th>` : ''}${t.fld ? `<th scope="col" class="num">${esc(t.label || t.fld)}</th>` : ''}${t.fld && t.marked ? `<th scope="col" class="num">${esc(T('at places inside'))}</th>` : ''}</tr></thead>
        <tbody>${top.map(([id, x]) => `<tr><th scope="row">${esc(muniName(id))}</th><td class="num">${fmt(x.n)}</td>${t.marked ? `<td class="num">${fmt(x.n_in)}</td>` : ''}${t.fld ? `<td class="num">${fmt(x.sum)}</td>` : ''}${t.fld && t.marked ? `<td class="num">${fmt(x.sum_in)}</td>` : ''}</tr>`).join('')}</tbody></table></div></details>`; }
    return `<li class="ws-step${r && r.error ? ' bad' : r ? ' done' : ''}"><div class="ws-step-head"><span class="ws-num">${i + 1}</span><b>${esc(ops[stp.op])}</b>${i ? `<button type="button" class="icon-btn small" data-wf="del" data-i="${i}" aria-label="${esc(T('Remove step {n}', { n: i + 1 }))}">${icon('close')}</button>` : ''}</div>
      <p class="ws-muted ws-step-help">${esc(HELP()[stp.op])}</p><div class="ws-step-ctl">${ctl}</div>${r ? (r.error ? `<p class="ws-bad" role="alert">${icon('error')}${esc(r.error)}</p>` : `<p class="ws-ok">${icon('check_circle')}${esc(r.text)}</p>${look}`) : `<p class="ws-muted">${esc(S.running ? T('Running…') : T('Not run yet.'))}</p>`}</li>`;
  }
  function render() {
    if (!el('wfBody')) return;   // on the map there is no page to draw (compute)
    const saved = store.get('twin.flows', []), W = S.W, last = S.results[S.results.length - 1], done = !S.running && W && S.results.length === W.steps.length && last && last.out, ops = OPS(), EX = EXAMPLES(), tag = `<span class="ws-tag">${esc(T('Example'))}</span>`;
    el('wfBody').innerHTML = `<div class="ws-flows"><aside class="ws-flow-list">${EX.length ? `<h2>${esc(T('Examples'))}</h2>` : ''}${EX.map(x => `<button type="button" class="ws-tile ws-ex${W && W.example === x.id ? ' on' : ''}" data-wf="example" data-ex="${esc(x.id)}"><span><span class="ws-ex-top">${tag}${esc(x.topic)}</span><b>${esc(x.name)}</b><i>${esc(x.ask)}</i></span></button>`).join('')}<button type="button" class="btn" data-wf="new">${icon('add')}${esc(T('New empty workflow'))}</button>
        <h2>${esc(T('Saved in this browser'))}</h2>${saved.map(w => `<div class="ws-flow-row"><button type="button" class="ws-tile${W && W.id === w.id ? ' on' : ''}" data-wf="open" data-id="${esc(w.id)}"><span><b>${esc(w.name)}</b><i>${esc(Tn(w.steps.length, '{n} step', '{n} steps'))}</i></span></button><button type="button" class="icon-btn small" data-wf="forget" data-id="${esc(w.id)}" aria-label="${esc(T('Delete {name}', { name: w.name }))}">${icon('delete')}</button></div>`).join('') || `<p class="ws-muted">${esc(T('None yet.'))}</p>`}
        <p class="ws-muted">${esc(T('Steps run here, in your browser, on the published files. Nothing is uploaded. A workflow that should run on a schedule needs a server; that is not built.'))}</p></aside>
      <section class="ws-flow-main" aria-live="polite">${W ? `<div class="ws-save">${W.example ? tag : ''}<input id="wfName" type="text" maxlength="80" value="${esc(W.name)}" aria-label="${esc(T('Name of the workflow'))}"><button type="button" class="btn primary" data-wf="run"${S.running ? ' disabled' : ''}>${icon('play_arrow')}${esc(S.running ? T('Running…') : T('Run'))}</button><button type="button" class="btn" data-wf="save">${icon('save')}${esc(T('Save'))}</button></div>${W.example ? `<p class="ws-muted">${esc(T('Change any step and press Run to see the result change. Save keeps your own copy in this browser; the example stays as it is.'))}</p>` : ''}
        <ol class="ws-steps">${W.steps.map(stepCard).join('')}</ol>
        <div class="ws-step-ctl"><span class="ws-muted">${esc(T('Add a step:'))}</span>${['filter', 'within', 'group', 'output'].map(k => `<button type="button" class="btn small" data-wf="add" data-op="${k}">${esc(ops[k].split(':')[0])}</button>`).join('')}</div>
        ${done ? `<div class="ws-flow-out"><p><b>${esc(T('What this result says, and what it does not.'))}</b> ${esc(W.steps.some(x => x.op === 'within') ? T("It counts places whose point lies inside an area's outline. It does not know a building's floor height, whether it has flooded, or where the people who use it live. Only the point is tested, not the whole property.") : T('It counts the places left on the list, by municipio.'))}${S.notes.map(n => ' ' + esc(n)).join('')}</p>
          <div class="btn-row">${canLink() ? `<a class="btn primary" id="wfToMap" href="${esc(mapHref(W, last.out))}">${icon('map')}${esc(T('Show on map'))}</a>` : ''}<button type="button" class="btn" data-wf="csv">${icon('download')}${esc(T('Download the table (CSV)'))}</button><button type="button" class="btn" data-wf="mapcsv">${icon('download')}${esc(T('Download it for the map'))}</button></div>
          <p class="ws-muted">${esc(T('Show on map shades the 78 municipios by this result. The map names it "Computed from…", so it is not read as a figure a source published. The link holds the steps, not the numbers: whoever opens it gets the result counted again from the published files, so you can copy it or save the map.'))}</p></div>` : ''}`
        : `<div class="ws-empty-card"><b>${esc(T('A workflow is a list of steps with a result at each one.'))}</b><p>${esc(EX.length ? T('Open an example to see one run, step by step. Then change a step, or start an empty workflow.') : T('Start an empty workflow.'))}</p><div class="btn-row">${EX.map((x, i) => `<button type="button" class="btn${i ? '' : ' primary'}" data-wf="example" data-ex="${esc(x.id)}">${esc(T('Open the example: {name}', { name: x.name }))}</button>`).join('')}</div></div>`}</section></div>`;
  }
  /** Open an example by its id and run it; false when there is none by that id. */
  function example(id) { const x = EXAMPLES().find(e => e.id === id); if (!x) return false; S.W = { id: 'wf' + Date.now(), name: x.name, example: x.id, steps: JSON.parse(JSON.stringify(x.steps)) }; run(); return true; }
  const fromHash = () => { const m = /^#example=([a-z]+)$/.exec(location.hash || ''); return !!m && example(m[1]); };
  function wire() {
    const body = el('wfBody'), name = () => { const n = el('wfName'); if (n && S.W) S.W.name = (n.value || S.W.name).trim().slice(0, 80); };
    body.addEventListener('click', (e) => {
      const a = e.target.closest('#wfToMap'); if (a && S.W) { name(); const out = (S.results[S.results.length - 1] || {}).out; if (out) a.setAttribute('href', mapHref(S.W, out)); return; }   // the name as it is typed now
      const b = e.target.closest('button'); if (!b || !b.dataset.wf) return; const k = b.dataset.wf, i = +b.dataset.i, saved = store.get('twin.flows', []);
      if (k === 'example') example(b.dataset.ex);
      else if (k === 'new') { S.W = { id: 'wf' + Date.now(), name: T('My workflow'), steps: [{ op: 'source', ref: (S.sources[0] || {}).file }] }; S.results = []; render(); }
      else if (k === 'open') { const w = saved.find(x => x.id === b.dataset.id); if (w) { S.W = JSON.parse(JSON.stringify(w)); run(); } }
      else if (k === 'forget') { store.set('twin.flows', saved.filter(x => x.id !== b.dataset.id)); render(); }
      else if (k === 'run') { name(); run(); }
      else if (k === 'save') { name(); delete S.W.example; store.set('twin.flows', saved.filter(x => x.id !== S.W.id).concat(JSON.parse(JSON.stringify(S.W))).slice(-40)); render(); }   // a saved example is the visitor's own workflow
      else if (k === 'del') { name(); S.W.steps.splice(i, 1); S.results = S.results.slice(0, i); render(); }
      else if (k === 'add') { name(); S.W.steps.push(b.dataset.op === 'within' ? { op: 'within', area: (S.areas[0] || [])[0] } : b.dataset.op === 'output' ? { op: 'output', name: S.W.name } : { op: b.dataset.op }); render(); }
      else if (k === 'csv' || k === 'mapcsv') { const out = S.results[S.results.length - 1].out, nm = (S.W.steps[S.W.steps.length - 1].name || S.W.name); (k === 'csv' ? plainCsv : mapCsv)(out, nm); }
    });
    body.addEventListener('change', (e) => { const t = e.target; if (!t.dataset.wf || !S.W) return; const i = +t.dataset.i, k = t.dataset.wf, st = S.W.steps[i], N = names(); name();
      if (k === 'field' && ((N[st.field] || [])[1] || (N[t.value] || [])[1])) st.value = '';   // a column with its own list of values: the value of the other column does not carry over
      st[k] = t.value; S.results = S.results.slice(0, i); render(); });
  }
  /** What a run needs: the registry's files of points, the outline files it holds, and the municipios' outlines. Read once; a failure is tried again on the next call. */
  let loading = null;
  function load() {
    return loading || (loading = Promise.all([fetchJson('data/registry.json'), fetchJson('data/municipios.geojson')]).then(([reg, muni]) => { setUp(reg, muni); }, (e) => { loading = null; throw e; }));
  }
  async function start() {
    if (!el('wfBody')) return;   // loaded by the map for a link's workflow: nothing to draw here
    el('wfBody').innerHTML = `<div class="ws-empty-card" role="status">${esc(T('Loading the list of files…'))}</div>`;
    try { await load(); }
    catch (e) { el('wfBody').innerHTML = `<div class="ws-empty-card" role="alert"><b>${esc(T('The list of files could not be loaded.'))}</b><p>${esc(T('Check your connection.'))}</p><button type="button" class="btn" id="wfRetry">${esc(T('Try again'))}</button></div>`; el('wfRetry').onclick = start; return; }
    wire(); window.addEventListener('hashchange', fromHash); if (!fromHash()) render();
  }
  function setUp(reg, muni) {
    const files = reg.files || [], have = new Set(files.map(f => f.file));
    S.muni = index(muni.features);
    // every published file of points, by its own title (the registry says "points" in it); the newest file of points appears here without an edit
    S.sources = files.filter(f => /\.geojson$/.test(f.file) && /\bpoints\b/i.test(f.title || '') && (f.records || 0) <= 20000).map(f => ({ file: f.file, title: (I18N.lang === 'es' && f.title_es) || f.title })).sort((a, b) => a.title.localeCompare(b.title));
    S.areas = AREAS().filter(a => have.has(a[2]));
  }
  window.Workflows = { state: S, run, example, compute, variables, toToken, fromToken, keyOf, mapHref, _test: { inPoly, index, hit, edge, plainCsv, mapCsv, EXAMPLES, NAMES, CAVEATS } };
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', start); else start();
})();
