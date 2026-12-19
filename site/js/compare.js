/* PR Data Observatory: municipalities side by side (compare.html#m=72013,72113; docs/municipality-focus.md).

   Two to four municipalities, each with its own map (its real geography: the base map inside its boundary, everything outside covered) and one table that gives
   the same indicator for the same period in each of them. The page holds no data and no calculation of its own:
   - the datasets, periods, formats, rescalings and "no value" texts are the engine's (js/core/engine.js, through js/core/datasets.js, as the area profile);
   - the rows and the CSV are js/core/compare.js; the boundaries, the cover and the address are js/core/munifocus.js (both run in Node: tests/compare.test.js);
   - the base map is js/core/basemap.js, loaded once for every map of the page.
   - the list of indicators in the data panel is the main map's (js/core/panel.js `browse`), with this page's own controls for each dataset.
   The whole view is in the address (m, i, mi, y, t, bm, ss, d, pp), so a link, a reload and Back / Forward give it back. Text goes through T / Tn / Th.

   One selection, one path. The table's rows (CMP.s.rows, in order; a row is a dataset AND a rescaling) and the row the maps are shaded by (CMP.s.map) change
   only through choose() and commit(): the data panel, the "shaded by" menu and the table's own buttons all call them, so they cannot disagree.
   What the panel shows while a person looks for data (the search text, the open groups, where it is scrolled) is UI below: it is not in the address, so
   typing in the search makes no history entry. */

const CMP_BRIEF = { start: /(^#|&)brief=1(?=&|$)/.test(location.hash), p: null };   // the brief (js/compare_brief.js) is loaded on first use: its key is read here, before this file rewrites the address
function briefLib() {   // the brief's code and its Spanish, once
  return CMP_BRIEF.p || (CMP_BRIEF.p = Promise.all([I18N.load('comparebrief'), new Promise((ok, fail) => { const s = document.createElement('script'); s.src = 'js/compare_brief.js?v=1'; s.onload = ok; s.onerror = () => fail(new Error('js/compare_brief.js')); document.head.appendChild(s); })])
    .catch(e => { CMP_BRIEF.p = null; throw e; }));
}
function briefOpen() {   // the Brief button, before the file is here
  const b = document.getElementById('cmpBrief'), say = document.getElementById('cmpStatus');
  briefLib().then(() => CmpBrief.open(), () => { if (say) say.textContent = T('The brief could not be loaded. Check your connection and try again.'); if (b) b.focus(); });
}
const CMP = { E: Core.engine.create(), ix: null, fc: null, muni: null, year: 2026, complete: false, failed: [], s: null, maps: new Map(), fitKey: '', B: null, bmWait: null, focus: null, sizes: null };
const UI = { q: '', open: null, drawer: false, opener: null };   // the data panel as the person left it: never in the address
const MF = Core.munifocus, CP = Core.compare;
const FIRST = ['econ', 'hous', 'popu'];   // names in Core.datasets.FILES: enough for the overview; the other files follow
const LEFT_OUT = ['wcrp'];                // barrio values only: no municipio has one
const TOPIC_ROWS = 12;                    // a topic opens with its first rows; the rest are one "Add indicator" away
const ic = (n) => `<span class="ms-icon" aria-hidden="true">${n}</span>`;
const still = () => matchMedia('(prefers-reduced-motion: reduce)').matches;
const narrow = () => matchMedia('(max-width: 760px)').matches;
const drawer = () => matchMedia('(max-width: 900px)').matches;   // the data panel is a drawer over the page, not a column beside it
const coarse = () => matchMedia('(pointer: coarse)').matches;   // a finger: one-finger moves scroll the page, they do not drag a map
const same = (a, b) => !!a && !!b && a.key === b.key && (a.norm || 'value') === (b.norm || 'value');
const nameOf = (id) => CMP.ix.nameOf(id);
const say = (msg) => { $('#cmpStatus').textContent = msg || ''; };
const store = { get: (k, d) => { try { const v = JSON.parse(localStorage.getItem(k)); return v == null ? d : v; } catch { return d; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); return true; } catch { return false; } } };

// ── The state: read from the address, written to it ─────────────────────────
const defaults = () => [CP.OVERVIEW[0], { key: CP.AREA }, ...CP.OVERVIEW.slice(1)].filter(r => r.key === CP.AREA || CMP.E.V[r.key] || !CMP.complete).map(r => ({ key: r.key, norm: r.norm || 'value' }));
function readState() {
  // until every file has arrived a key may be a dataset still on its way; when a file failed it may be one of that file's, and its row says so
  const E = CMP.E, has = (k) => k === CP.AREA || !!E.V[k] || !CMP.complete || CMP.failed.length > 0;
  const s = MF.readCompare(location.hash, { valid: CMP.ix.byId, has, offers: (k, n) => !E.V[k] || Core.normalize.options(E.V[k]).some(o => o[0] === n) });
  s.rows.forEach(r => { r.norm = r.norm || 'value'; });
  if (!s.rows.length && !s.given) { s.rows = defaults(); s.topic = 'overview'; }   // a link that names no rows opens with the overview; "i=" with nothing is a table the person emptied
  if (s.map) s.map.norm = s.map.norm || 'value';
  if (!s.map || s.map.key === CP.AREA || !s.rows.some(r => same(r, s.map))) s.map = s.rows.find(r => r.key !== CP.AREA) || null;
  CMP.s = s;
  if (CMP.complete && s.unknown.length) say(T('This link names indicators the Observatory does not have: {ids}. They were left out.', { ids: s.unknown.join(', ') }));
}
/** A change by the person: a new history entry, so Back undoes it. */
function commit(patch, focus) {
  CMP.s = { ...CMP.s, ...patch, given: true, unknown: [] }; CMP.focus = focus || null;
  if (!CMP.s.map || !CMP.s.rows.some(r => same(r, CMP.s.map))) CMP.s.map = CMP.s.rows.find(r => r.key !== CP.AREA) || null;
  if (CMP.s.pair && CMP.s.pair.some(p => p >= CMP.s.m.length)) CMP.s.pair = null;
  const h = MF.writeCompare(CMP.s);
  if (h !== location.hash) history.pushState(null, '', location.pathname + location.search + h);
  render();
}
window.addEventListener('popstate', () => { if (typeof CmpBrief !== 'undefined') CmpBrief.nav(); if (CMP.ix) { readState(); render(); } });   // the brief first: it reads the address before the drawing rewrites it

// ── The selection: the rows of the table and the row on the maps ────────────
const rowName = (r) => (r.key === CP.AREA ? T('Land area') : CMP.E.V[r.key] ? CMP.E.title({ key: r.key, norm: r.norm }, CMP.s.year) : r.key);
/** The row that takes the maps when the rows in `gone` (positions) leave: the next one that stays, else the nearest before; land area is never on the maps. */
function nextOnMaps(rows, gone) {
  const at = rows.findIndex(r => same(r, CMP.s.map)), ok = (k) => !gone.includes(k) && rows[k].key !== CP.AREA;
  if (at < 0 || !gone.includes(at)) return CMP.s.map;
  for (let k = at + 1; k < rows.length; k++) if (ok(k)) return rows[k];
  for (let k = at - 1; k >= 0; k--) if (ok(k)) return rows[k];
  return null;
}
/** Every control that adds a row, puts a row on the maps or removes rows comes here (the data panel, the "shaded by" menu, the table).
    'show': the row goes on the maps, and into the table first when it is not there (never twice). 'remove': `row` is one row, or a function that says which. */
function choose(op, row, focus) {
  const s = CMP.s;
  if (op === 'show') {
    if (row.key === CP.AREA) return;
    const there = s.rows.some(r => same(r, row)), name = rowName(row);
    if (there && same(s.map, row)) return say(T('The maps already show: {name}', { name }));
    say(there ? T('The maps now show: {name}', { name }) : T('Added to the table and shown on the maps: {name}', { name }));
    return commit(there ? { map: row } : { rows: [...s.rows, row], map: row, topic: null }, focus);
  }
  if (op === 'remove') {
    const hit = typeof row === 'function' ? row : (r) => same(r, row), gone = s.rows.map((r, k) => (hit(r) ? k : -1)).filter(k => k >= 0); if (!gone.length) return;
    const rows = s.rows.filter((_, k) => !gone.includes(k)), map = nextOnMaps(s.rows, gone), was = rowName(s.rows[gone[0]]);
    say(!rows.length ? T('Removed: {name}. The table is empty and the maps are not shaded.', { name: was }) : map && !same(map, s.map) ? T('Removed: {name}. The maps now show: {next}', { name: was, next: rowName(map) }) : T('Removed: {name}', { name: was }));
    return commit({ rows, map, topic: null }, focus);
  }
}

// ── Loading ─────────────────────────────────────────────────────────────────
async function boot() {
  const [meta, muni, fc] = await Promise.all(['data/meta.json', 'data/municipalities.json', 'data/municipios.geojson'].map(p => fetchJson(p)));
  Object.assign(CMP, { muni, fc, ix: MF.index(fc.features), year: +((meta.generated_at || '').slice(0, 4)) || 2026 });
  $('#snapshotLabel').innerHTML = `<b>${esc(snapshotLabel(meta.label))}</b>`;
  const first = await Core.datasets.fetchFiles(fetchJson, FIRST);
  CMP.docs = first.docs; CMP.failed = first.failed;
  Core.datasets.apply(CMP.E, CMP.docs, muni, CMP.year);
  readState(); wire();
  history.replaceState(null, '', location.pathname + location.search + MF.writeCompare(CMP.s));   // the address says what the page shows, defaults included
  render();
  // every other file, fetched once for all the municipalities; a file that fails leaves its datasets out and the page says which
  const rest = await Core.datasets.fetchFiles(fetchJson, Core.datasets.FILES.map(f => f.name).filter(n => !FIRST.includes(n) && !LEFT_OUT.includes(n)));
  const X = Core.engine.create();
  Core.datasets.apply(X, { ...CMP.docs, ...rest.docs }, muni, CMP.year);
  Object.assign(CMP, { E: X, failed: [...CMP.failed, ...rest.failed], complete: true });
  readState(); history.replaceState(null, '', location.pathname + location.search + MF.writeCompare(CMP.s)); render();
}

// ── The municipalities compared ─────────────────────────────────────────────
/** The positions shown: all of them on a wide screen, two at a time on a phone (the pair is in the address). */
function shown() {
  const n = CMP.s.m.length;
  if (!narrow() || n <= 2) return CMP.s.m.map((_, k) => k);
  return CMP.s.pair || [0, 1];
}
function renderPlaces() {
  const s = CMP.s, all = CMP.ix.names.map((n, k) => [CMP.ix.ids[k], n]).sort((a, b) => a[1].localeCompare(b[1], 'es')), n = s.m.length;
  const opts = (id) => all.map(([i, nm]) => `<option value="${i}"${i === id ? ' selected' : ''}>${esc(nm)}</option>`).join('');
  $('#cmpPlaces').innerHTML = s.m.map((id, k) => `<div class="cmp-place" data-id="${id}">
      <span class="cmp-n" aria-hidden="true">${k + 1}</span>
      <select class="cmp-name" data-replace="${id}" aria-label="${esc(T('Municipality {n}: {name}. Choose another to put in its place', { n: k + 1, name: nameOf(id) }))}">${opts(id)}</select>
      <button type="button" class="icon-btn small" data-move="-1" data-id="${id}"${k ? '' : ' disabled'} aria-label="${esc(T('Move {name} earlier', { name: nameOf(id) }))}">${ic('chevron_left')}</button>
      <button type="button" class="icon-btn small" data-move="1" data-id="${id}"${k < n - 1 ? '' : ' disabled'} aria-label="${esc(T('Move {name} later', { name: nameOf(id) }))}">${ic('chevron_right')}</button>
      <button type="button" class="icon-btn small" data-remove="${id}" aria-label="${esc(T('Remove {name} from the comparison', { name: nameOf(id) }))}">${ic('close')}</button>
    </div>`).join('')
    + (n < MF.MAX ? `<div class="cmp-addbox"><label class="sr-only" for="cmpAddM">${esc(T('Add municipality'))}</label><input id="cmpAddM" list="cmpAllM" type="search" autocomplete="off" placeholder="${esc(T('Add municipality…'))}"><datalist id="cmpAllM">${all.filter(([i]) => !s.m.includes(i)).map(([, nm]) => `<option value="${esc(nm)}">`).join('')}</datalist><button type="button" class="btn primary" id="cmpAddBtn">${ic('add')}${esc(T('Add'))}</button></div>`
      : `<span class="cmp-full">${esc(T('Four municipalities is the most a comparison holds. Remove one to add another.'))}</span>`);
  const P = $('#cmpPlaces');
  P.querySelectorAll('[data-replace]').forEach(el => { el.onchange = () => { const was = el.dataset.replace, to = el.value; say(s.m.includes(to) ? T('{a} and {b} changed places.', { a: nameOf(to), b: nameOf(was) }) : T('{a} replaced {b}.', { a: nameOf(to), b: nameOf(was) })); commit({ m: MF.replace(s.m, was, to) }, `[data-replace="${to}"]`); }; });
  P.querySelectorAll('[data-move]').forEach(el => { el.onclick = () => commit({ m: MF.move(s.m, el.dataset.id, +el.dataset.move) }, `[data-move="${el.dataset.move}"][data-id="${el.dataset.id}"]`); });
  P.querySelectorAll('[data-remove]').forEach(el => { el.onclick = () => { say(T('{name} was removed.', { name: nameOf(el.dataset.remove) })); commit({ m: MF.remove(s.m, el.dataset.remove), pair: null }, '#cmpAddM'); }; });
  const inp = $('#cmpAddM');
  if (inp) {
    const go = () => {
      const txt = inp.value.trim(); if (!txt) return;
      const id = CMP.ix.find(txt);
      if (!id) return say(T('No municipality named "{name}". Pick one from the list.', { name: txt }));
      if (s.m.includes(id)) return say(T('{name} is already in the comparison.', { name: nameOf(id) }));
      say(T('{name} was added.', { name: nameOf(id) })); commit({ m: MF.add(s.m, id, CMP.ix.byId) }, '#cmpAddM');
    };
    inp.onchange = go; inp.onkeydown = (e) => { if (e.key === 'Enter') { e.preventDefault(); go(); } };
    $('#cmpAddBtn').onclick = go;
  }
  if (!n) say(T('Choose a municipality to start.')); else if (n === 1 && !$('#cmpStatus').textContent) say(T('Add a second municipality to compare it with {name}.', { name: nameOf(s.m[0]) }));
  // the pair shown on a phone: every municipality stays in the comparison, two are on the screen
  const pr = $('#cmpPair'), sh = shown();
  pr.hidden = !(narrow() && n > 2);
  if (!pr.hidden) {
    const pick = (slot) => `<select data-pair="${slot}" aria-label="${esc(slot ? T('Second municipality shown') : T('First municipality shown'))}">${s.m.map((id, k) => `<option value="${k}"${k === sh[slot] ? ' selected' : ''}>${k + 1}. ${esc(nameOf(id))}</option>`).join('')}</select>`;
    pr.innerHTML = `<span>${esc(T('Showing two of {n} on this screen:', { n }))}</span> ${pick(0)} ${pick(1)}`;
    pr.querySelectorAll('[data-pair]').forEach(el => { el.onchange = () => { const p = sh.slice(), slot = +el.dataset.pair, v = +el.value; if (p[1 - slot] === v) p[1 - slot] = p[slot]; p[slot] = v; commit({ pair: p }, `[data-pair="${slot}"]`); }; });
  }
  const first = s.m[0];
  $('#cmpBack').href = 'index.html' + location.search + (first ? '#' + encodeURIComponent(nameOf(first)) + '&mf=1' + (s.map && s.map.key !== CP.AREA ? '&e=' + encodeURIComponent(s.map.key + '.f.' + s.map.norm) + (s.year ? '&ey=' + s.year : '') : '') + (s.bm ? '&bm=' + s.bm : '') : '');
}

// ── What every map and column shows ─────────────────────────────────────────
function rowsNow(pos) {
  const E = CMP.E, idx = pos.map(k => E.geo.ids.indexOf(CMP.s.m[k]));
  return CMP.s.rows.map(r => CP.row(E, r, CMP.s.year, idx) || { key: r.key, norm: r.norm, pending: true });
}
function renderControls() {
  const E = CMP.E, s = CMP.s;
  const mi = $('#cmpMapInd'), cand = s.rows.filter(r => r.key !== CP.AREA);
  mi.innerHTML = cand.length ? cand.map(r => `<option value="${esc(MFtoken(r))}"${same(r, s.map) ? ' selected' : ''}>${esc(rowName(r))}</option>`).join('') : `<option value="">${esc(T('Add an indicator first'))}</option>`;
  mi.disabled = !cand.length;
  const ys = [...new Set(s.rows.flatMap(r => { const v = E.V[r.key]; return v && !Core.time.isFixed(v) ? v.ys : []; }))].sort((a, b) => b - a);
  if (s.year && !ys.includes(s.year)) ys.unshift(s.year);
  $('#cmpYear').innerHTML = `<option value="">${esc(T('Latest: each indicator\'s own latest period'))}</option>` + ys.map(y => `<option value="${y}"${y === s.year ? ' selected' : ''}>${y}</option>`).join('');
  $('#cmpSame').checked = s.same; $('#cmpDiff').checked = s.diff;
  // topics, from the datasets' own groups
  const tp = CP.topics(E, Core.datasets.sortGroups), isOverview = s.topic === 'overview';
  $('#cmpTopic').innerHTML = (!s.topic ? `<option value="" selected>${esc(T('Your own selection'))}</option>` : '') + `<option value="overview"${isOverview ? ' selected' : ''}>${esc(T('Overview'))}</option>` + tp.map(t => `<option value="${esc(t.id)}"${s.topic === t.id ? ' selected' : ''}>${esc(T(t.sample).split(' · ')[0])} (${t.keys.length})</option>`).join('');
}

// ── The data panel: the main map's list of datasets, with this page's controls ─
const eligible = (v) => v.level !== 'barrio';   // a value for each municipality; a barrio-only dataset has none, and places, lines and zones are not in the engine at all
const groupOrder = () => Core.datasets.sortGroups(CMP.E.list().filter(eligible).map(v => v.group));
const tableNorms = (v) => Core.normalize.options(v).filter(o => o[0] !== 'change');   // the rescalings a row can show
function panelItem(v) {
  const s = CMP.s, name = T(v.label), mine = s.rows.filter(r => r.key === v.key), onMap = !!s.map && s.map.key === v.key, dict = CMP.E.dictId(v.key);
  return `<label class="ec-pick cmp-sel"><input type="checkbox" data-act="row"${mine.length ? ' checked' : ''} aria-label="${esc(mine.length ? T('{name}: selected. Untick to remove it from the table', { name }) : T('Add {name} to the table', { name }))}">${esc(mine.length ? T('Selected') : T('Add'))}</label>`
    + `<button type="button" class="cmp-mapbtn" data-act="map" aria-pressed="${onMap}" aria-label="${esc(onMap ? T('{name} is on the maps', { name }) : T('Show {name} on the maps', { name }))}">${ic('map')}${esc(onMap ? T('On maps') : T('Maps'))}</button>`
    + (dict ? `<a class="icon-btn small" data-act="info" href="dictionary.html${location.search}#${esc(dict)}" aria-label="${esc(T('Sources and definition of {name}', { name }))}" title="${esc(T('Sources and definition'))}">${ic('info')}</a>` : '');
}
/** Under a selected dataset: its other rescalings, each a row of its own (resident population and people per km² are two rows). */
function panelExtra(v) {
  const s = CMP.s, mine = s.rows.filter(r => r.key === v.key); if (!mine.length) return '';
  const more = tableNorms(v).filter(o => !mine.some(r => r.norm === o[0])); if (!more.length) return '';
  return `<div class="cmp-also"><label>${esc(T('Add another measure of it'))} <select data-also="${esc(v.key)}"><option value="">${esc(T('Choose…'))}</option>${more.map(o => `<option value="${esc(o[0])}">${esc(T(o[1]))}</option>`).join('')}</select></label></div>`;
}
/** The list is drawn again after a change, and stays where the person was: the open groups, the scroll position and the keyboard's place. */
function renderPanel() {
  const E = CMP.E, s = CMP.s, box = $('#cmpBrowse'), order = groupOrder();
  if (!UI.open) UI.open = new Set([(s.map && E.V[s.map.key] && E.V[s.map.key].group) || order[0]].filter(Boolean));
  const top = box.scrollTop, a = document.activeElement, at = a && box.contains(a) ? { key: (a.closest('[data-key]') || {}).dataset ? a.closest('[data-key]').dataset.key : null, act: a.dataset.act || null, also: a.dataset.also || null, group: a.tagName === 'SUMMARY' ? a.parentNode.dataset.group : null } : null;
  const r = Core.panel.browse(E, UI.q, order, null, () => false, { filter: eligible, actions: panelItem, extra: panelExtra, open: UI.open, empty: T('No indicator matches. Try another word.'),
    state: (v) => [s.rows.some(x => x.key === v.key) ? 'sel' : '', s.map && s.map.key === v.key ? 'onmap' : ''].filter(Boolean).join(' ') });
  box.innerHTML = r.html; box.scrollTop = top;
  if (at && !CMP.focus) {
    const q = at.also ? `[data-also="${at.also}"]` : at.group ? null : at.key && at.act ? `.ec-ds[data-key="${at.key}"] [data-act="${at.act}"]` : null;
    const el = q ? box.querySelector(q) : at.group ? [...box.querySelectorAll('details.ec-grp')].filter(d => d.dataset.group === at.group).map(d => d.querySelector('summary'))[0] : null;
    const to = el || (at.also ? box.querySelector(`.ec-ds[data-key="${at.also}"] [data-act="row"]`) : null);
    if (to) to.focus({ preventScroll: true });
  }
  const n = E.list().filter(eligible).length, inTable = s.rows.filter(x => x.key !== CP.AREA).length;
  $('#cmpCount').textContent = (UI.q.trim() ? Tn(r.n, '{n} indicator matches', '{n} indicators match', { n: r.n }) : Tn(n, '{n} indicator', '{n} indicators', { n })) + ' · ' + Tn(inTable, '{n} selected', '{n} selected', { n: inTable });
  $('#cmpElig').innerHTML = esc(CMP.complete ? T('This list has the indicators with a value for each municipality. Places, routes, zones and data published by barrio only cannot be compared this way.') : T('More indicators are still loading.'))
    + ` <a href="index.html${location.search}">${esc(T('See them on the main map'))}</a>`;
}
function setPanel(open, by) {
  const shell = $('#cmpShell'), panel = $('#cmpPanel'), btn = $('#cmpPanelOpen'), asDrawer = drawer();
  if (asDrawer) {
    UI.drawer = open; panel.classList.toggle('open', open); $('#cmpBackdrop').hidden = !open; $('#cmpMain').inert = open;
    if (open) { panel.setAttribute('role', 'dialog'); panel.setAttribute('aria-modal', 'true'); UI.opener = by || document.activeElement; $('#cmpFind').focus({ preventScroll: true }); }
    else { panel.removeAttribute('role'); panel.removeAttribute('aria-modal'); const o = UI.opener && document.contains(UI.opener) ? UI.opener : btn; UI.opener = null; if (by !== false) o.focus({ preventScroll: true }); }
  } else {
    shell.classList.toggle('panel-closed', !open); store.set(PANEL, open ? 1 : 0);
    if (!open && panel.contains(document.activeElement)) btn.focus({ preventScroll: true });
    if (open && by) $('#cmpFind').focus({ preventScroll: true });
  }
  btn.setAttribute('aria-expanded', String(open));
}
const PANEL = 'twin.compare.panel';
const panelOpen = () => (drawer() ? UI.drawer : !$('#cmpShell').classList.contains('panel-closed'));
/** The page's width class changed (a window resized, a phone turned): the drawer never stays open behind a docked panel, and the page is never left inert. */
function panelMode() {
  const panel = $('#cmpPanel'); UI.drawer = false; UI.opener = null;
  panel.classList.remove('open'); panel.removeAttribute('role'); panel.removeAttribute('aria-modal'); $('#cmpBackdrop').hidden = true; $('#cmpMain').inert = false;
  $('#cmpShell').classList.toggle('panel-closed', !drawer() && store.get(PANEL, 1) === 0);
  $('#cmpPanelOpen').setAttribute('aria-expanded', String(panelOpen()));
}
const MFtoken = (r) => r.key + (r.norm && r.norm !== 'value' ? '~' + r.norm : '');
const fromToken = (t) => { const [key, norm] = String(t).split('~'); return { key, norm: norm || 'value' }; };

function wire() {
  $('#cmpMapInd').onchange = (e) => e.target.value && choose('show', fromToken(e.target.value), '#cmpMapInd');
  $('#cmpYear').onchange = (e) => commit({ year: e.target.value ? +e.target.value : null }, '#cmpYear');
  $('#cmpSame').onchange = (e) => commit({ same: e.target.checked }, '#cmpSame');
  $('#cmpDiff').onchange = (e) => commit({ diff: e.target.checked }, '#cmpDiff');
  $('#cmpTopic').onchange = (e) => {   // a set replaces the rows, and the page says so beside the menu
    const id = e.target.value; if (!id) return;
    if (id === 'overview') { const rows = defaults(); say(T('The table now has the overview. It replaced the rows that were there.')); return commit({ rows, topic: 'overview', map: rows.find(r => r.key !== CP.AREA) || null }, '#cmpTopic'); }
    const t = CP.topics(CMP.E, Core.datasets.sortGroups).find(x => x.id === id); if (!t) return;
    const rows = t.keys.slice(0, TOPIC_ROWS).map(key => ({ key, norm: 'value' }));
    say(t.keys.length > TOPIC_ROWS ? T('The table now has the first {n} of {m} indicators of this set. It replaced the rows that were there; add the others from the list.', { n: TOPIC_ROWS, m: t.keys.length }) : T('The table now has this set. It replaced the rows that were there.'));
    commit({ rows, topic: id, map: rows[0] }, '#cmpTopic');
  };
  // the data panel: looking for data changes nothing but the list; a tick, "Maps" and "another measure" go through choose()
  const find = $('#cmpFind'), box = $('#cmpBrowse');
  find.oninput = () => { UI.q = find.value; box.scrollTop = 0; renderPanel(); };
  find.onkeydown = (e) => { if (e.key === 'Enter') e.preventDefault(); };
  box.addEventListener('toggle', (e) => { const d = e.target; if (UI.q.trim() || !d.matches || !d.matches('details.ec-grp')) return; d.open ? UI.open.add(d.dataset.group) : UI.open.delete(d.dataset.group); }, true);   // while searching every group is open: that is not the person's choice
  box.addEventListener('change', (e) => {
    const c = e.target.closest('input[data-act="row"]'), also = e.target.closest('select[data-also]');
    if (c) { const key = c.closest('.ec-ds').dataset.key; return c.checked ? choose('show', { key, norm: 'value' }) : choose('remove', (r) => r.key === key); }
    if (also && also.value) choose('show', { key: also.dataset.also, norm: also.value });
  });
  box.addEventListener('click', (e) => {
    const b = e.target.closest('button[data-act="map"]'); if (!b) return;
    const key = b.closest('.ec-ds').dataset.key, mine = CMP.s.rows.find(r => r.key === key);
    choose('show', mine || { key, norm: 'value' });
  });
  $('#cmpPanelOpen').onclick = (e) => setPanel(!panelOpen(), e.currentTarget);
  $('#cmpPanelClose').onclick = () => setPanel(false);
  $('#cmpBackdrop').onclick = () => setPanel(false);
  document.addEventListener('keydown', (e) => { if (e.key === 'Escape' && UI.drawer) { e.preventDefault(); setPanel(false); } });
  matchMedia('(max-width: 900px)').addEventListener('change', panelMode); panelMode();
  $('#cmpTable').addEventListener('click', (e) => {
    if (e.target.closest('[data-openpanel]')) return setPanel(true, e.target.closest('[data-openpanel]'));
    if (e.target.closest('[data-overview]')) { const rows = defaults(); return commit({ rows, topic: 'overview', map: rows.find(r => r.key !== CP.AREA) || null }, '#cmpMapInd'); }
  });
  $('#cmpCsv').onclick = () => {
    const pos = CMP.s.m.map((_, k) => k), rows = rowsNow(pos).filter(r => !r.pending), ids = CMP.s.m;
    saveFile({ name: 'compare_' + ids.join('_') + '.csv', rows: CP.table(rows, ids, ids.map(nameOf)), from: rows.flatMap(r => r.key === CP.AREA ? ['census_tiger'] : CMP.E.from(r.key)), blank: CMP.E.blanks(rows.filter(r => r.key !== CP.AREA).map(r => r.key)), note: CMP.E.periodNote(rows.filter(r => r.key !== CP.AREA).map(r => r.key)) });
  };
  $('#cmpBrief').onclick = briefOpen;   // js/compare_brief.js puts its own opening here once it is loaded
  $('#cmpLink').onclick = () => { const done = () => say(T('Link copied. It opens this comparison as it is now.')); (navigator.clipboard ? navigator.clipboard.writeText(location.href) : Promise.reject()).then(done, () => say(T('Copy the address from the address bar: this browser did not allow the copy.'))); };
  $('#cmpSave').onclick = saveView;
  matchMedia('(max-width: 760px)').addEventListener('change', () => render());
  document.addEventListener('themechange', () => CMP.maps.forEach(m => m.map.invalidateSize()));
  // the maps' boxes change width when the panel opens or closes and when the window is resized: each map is told its new size, and keeps the whole municipality
  // in sight (or the one shared scale) unless the person has moved it
  if (window.ResizeObserver) {
    let last = 0, wait = 0;
    CMP.sizes = new ResizeObserver(() => { const w = $('#cmpMaps').clientWidth; if (!w || w === last) return; const first = !last; last = w; if (first) return; cancelAnimationFrame(wait); wait = requestAnimationFrame(() => fitAll(shown().map(k => CMP.s.m[k]), true)); });
    CMP.sizes.observe($('#cmpMaps'));
  }
  window.addEventListener('pagehide', () => { CMP.maps.forEach(m => m.map.remove()); CMP.maps.clear(); if (CMP.sizes) { CMP.sizes.disconnect(); CMP.sizes = null; } });
  savedList();
}

// ── Saved comparisons: in this browser only, as the saved maps are ──────────
const SAVED = 'twin.compare';
function saveView() {
  const def = CMP.s.m.map(nameOf).join(', '), n = (window.prompt(T('Name this comparison. It is kept in this browser only.'), def) || '').trim().slice(0, 80); if (!n) return;
  const all = store.get(SAVED, {}); all[n] = { saved: new Date().toISOString(), hash: MF.writeCompare(CMP.s) };
  say(store.set(SAVED, all) ? T('Saved in this browser: {name}', { name: n }) : T('This browser did not let the comparison be saved.')); savedList();
}
function savedList() {
  let box = $('#cmpSaved'); if (!box) { box = document.createElement('details'); box.id = 'cmpSaved'; box.className = 'cmp-saved'; $('.cmp-controls').after(box); }
  const all = store.get(SAVED, {}), names = Object.keys(all).filter(n => /^#[\w\-.,~%=&]*$/.test(all[n].hash || '')).sort((a, b) => String(all[b].saved).localeCompare(String(all[a].saved)));
  box.hidden = !names.length;
  box.innerHTML = `<summary>${esc(Tn(names.length, '{n} saved comparison', '{n} saved comparisons', { n: names.length }))}</summary><ul>${names.map(n => `<li><a href="${esc(all[n].hash)}">${esc(n)}</a> <button type="button" class="icon-btn small" data-del="${esc(n)}" aria-label="${esc(T('Delete {name}', { name: n }))}">${ic('delete')}</button></li>`).join('')}</ul>`;
  box.querySelectorAll('[data-del]').forEach(b => { b.onclick = () => { const a = store.get(SAVED, {}); delete a[b.dataset.del]; store.set(SAVED, a); savedList(); }; });
}

// ── The maps ────────────────────────────────────────────────────────────────
/** The base map's script, once for the page; a failure leaves the boundaries and the figures as they are. */
function basemap() {
  if (!CMP.bmWait) {
    CMP.bmWait = (window.Core.basemap ? Promise.resolve() : new Promise((ok, fail) => { const sc = document.createElement('script'); sc.src = 'js/core/basemap.js?v=8'; sc.onload = ok; sc.onerror = () => fail(new Error('basemap')); document.body.appendChild(sc); })).then(() => {
      const B = CMP.B = Core.basemap, sel = $('#cmpBm'), l = I18N.lang === 'es' ? 'es' : 'en';
      sel.innerHTML = B.NAMES.map(n => `<option value="${n}">${esc(B.OPTIONS[n].name[l])}</option>`).join('');
      sel.value = B.valid(CMP.s.bm) ? CMP.s.bm : B.stored() || B.defaultOf('2d'); sel.disabled = false;
      sel.onchange = () => commit({ bm: sel.value }, '#cmpBm');
      return B;
    });
    CMP.bmWait.catch(() => { $('#cmpBm').innerHTML = `<option>${esc(T('Base map unavailable'))}</option>`; });
  }
  return CMP.bmWait;
}
function makeMap(id) {
  const f = CMP.ix.byId[id], el = document.createElement('figure'); el.className = 'cmp-map'; el.dataset.id = id;
  el.innerHTML = `<figcaption><span class="cmp-n" aria-hidden="true"></span><b class="nm"></b><span class="val"></span></figcaption><div class="cmp-mapbox"></div><p class="cmp-mapnote"></p>`;
  $('#cmpMaps').appendChild(el);
  // the wheel and one finger belong to the page: a map zooms by its + and − buttons (and a pinch), and is dragged with a mouse only
  const map = L.map(el.querySelector('.cmp-mapbox'), { zoomControl: true, scrollWheelZoom: false, dragging: !coarse(), zoomSnap: 0.25, zoomAnimation: !still(), fadeAnimation: !still(), markerZoomAnimation: !still() });
  map.attributionControl.setPrefix('');
  L.control.scale({ imperial: true, position: 'bottomleft' }).addTo(map);
  map.zoomControl.getContainer().querySelectorAll('a').forEach(a => a.setAttribute('aria-label', a.classList.contains('leaflet-control-zoom-in') ? T('Zoom in') : T('Zoom out')));
  map.createPane('cmpmask').style.zIndex = 645;   // over every layer pane, as on the main map: nothing outside the municipality shows or answers
  const R = L.svg({ pane: 'cmpmask', padding: 1 }), mk = MF.mask(f.geometry);
  const fill = L.polygon(mk.outline, { stroke: false, fillOpacity: 0, interactive: false, attribution: T('Boundaries: US Census 2020') }).addTo(map);
  [mk.veil, ...mk.islands].forEach(r => L.polygon(r, { renderer: R, pane: 'cmpmask', stroke: false, fillOpacity: 1, className: 'focus-veil', interactive: true }).addTo(map));
  L.polygon(mk.outline, { renderer: R, pane: 'cmpmask', fill: false, weight: 2.5, color: '#FF4D38', interactive: false }).addTo(map);
  const m = { el, map, fill, bm: null, bounds: MF.bounds(f.geometry), moved: false };
  map.on('dragstart', () => { m.moved = true; });
  map.zoomControl.getContainer().addEventListener('click', () => { m.moved = true; });
  map.fitBounds(m.bounds, { padding: [14, 14], animate: false });
  basemap().then(B => {
    if (!CMP.maps.has(id)) return;   // removed while the script was on its way
    m.bm = B.leaflet(map, { style: B.valid(CMP.s.bm) ? CMP.s.bm : B.stored(), onState: (st, msg) => { el.querySelector('.cmp-mapnote').textContent = st === 'off' ? (msg || T('The base map did not load. The boundary and the figures are still right.')) : ''; } });
  }, () => { el.querySelector('.cmp-mapnote').textContent = T('The base map did not load. The boundary and the figures are still right.'); });
  CMP.maps.set(id, m);
  return m;
}
/** The classes of the indicator the maps are shaded by: cut from all 78 municipios for the period shown, so a color means the same in every map and
    adding or removing a municipality changes none. */
function shading() {
  const E = CMP.E, s = CMP.s, v = s.map && E.V[s.map.key]; if (!v) return null;
  const all = E.geo.ids.slice(0, E.geo.pr).map((_, i) => i), r = CP.row(E, s.map, s.year, all); if (!r || r.status !== 'ok') return { r, v, none: true };
  const Lr = { key: v.key, norm: s.map.norm, classes: v.classes || 'quantile', ramp: Core.palettes.DEFAULT_RAMP, fixed: false }, b = E.breaks(Lr, r.year), ramp = b.div ? Core.palettes.diverging('blue') : Core.palettes.ramp(Core.palettes.DEFAULT_RAMP);
  const color = (i) => { const c = r.cells[i]; if (!c || c.status !== 'value') return null; const k = Core.classify.classOf(b, c.value); return k < 0 ? null : ramp[k]; };
  return { r, v, Lr, b, ramp, color };
}
function renderMaps() {
  const host = $('#cmpMaps'), s = CMP.s, pos = shown(), ids = pos.map(k => s.m[k]), sh = shading();
  for (const [id, m] of CMP.maps) if (!ids.includes(id)) { m.map.remove(); m.el.remove(); CMP.maps.delete(id); }   // a map that leaves takes its listeners with it
  host.dataset.n = ids.length; host.hidden = !ids.length;
  ids.forEach((id, k) => {
    const m = CMP.maps.get(id) || makeMap(id), i = CMP.E.geo.ids.indexOf(id), c = sh && !sh.none ? sh.r.cells[i] : null, col = sh && !sh.none ? sh.color(i) : null;
    if (host.children[k] !== m.el) host.insertBefore(m.el, host.children[k] || null);
    m.el.querySelector('.cmp-n').textContent = pos[k] + 1; m.el.querySelector('.nm').textContent = nameOf(id);
    m.el.querySelector('.val').textContent = !sh ? '' : sh.none ? T('No data for this period') : c.text;
    m.el.querySelector('.val').classList.toggle('miss', !!sh && (sh.none || c.status !== 'value'));
    m.fill.setStyle(col ? { fillColor: col, fillOpacity: .5 } : { fillOpacity: 0 });
    m.el.querySelector('.cmp-mapbox').setAttribute('role', 'group');
    m.el.querySelector('.cmp-mapbox').setAttribute('aria-label', T('Map of {name}. The table below gives its figures.', { name: nameOf(id) }));
    if (m.bm && CMP.B && CMP.B.valid(s.bm) && m.bm.name !== s.bm) m.bm.set(s.bm);
  });
  if (CMP.B && CMP.B.valid(s.bm) && $('#cmpBm').value !== s.bm) $('#cmpBm').value = s.bm;
  // fitted again only when the set, their order or the scale rule changed: a person's own pan and zoom stay otherwise
  const key = ids.join(',') + '|' + s.same + '|' + narrow();
  if (key !== CMP.fitKey) { CMP.fitKey = key; requestAnimationFrame(() => fitAll(ids)); }
}
/** resized: the boxes changed size and nothing else did. The shared scale is worked out again for the new size; without it, a map the person has moved
    keeps its own view. */
function fitAll(ids, resized) {
  const ms = ids.map(id => CMP.maps.get(id)).filter(Boolean), pad = L.point(28, 28);
  ms.forEach(m => m.map.invalidateSize({ animate: false }));
  if (CMP.s.same && ms.length > 1) {   // one zoom for all: the largest municipality sets it, each map keeps its own center
    const z = Math.min(...ms.map(m => m.map.getBoundsZoom(m.bounds, false, pad)));
    ms.forEach(m => { m.map.setView(L.latLngBounds(m.bounds).getCenter(), z, { animate: false }); m.moved = false; });
  } else ms.forEach(m => { if (resized && m.moved) return; m.map.fitBounds(m.bounds, { padding: [14, 14], animate: false }); m.moved = false; });
}
function renderLegend() {
  const sh = shading(), box = $('#cmpLegend'), E = CMP.E;
  if (!sh) { box.innerHTML = CMP.s.m.length ? `<p class="note">${esc(CMP.s.rows.length ? T('The maps are not shaded: no row of the table can be shown on a map.') : T('The maps are not shaded: no indicator is selected.'))}</p>` : ''; return; }
  const head = `<b>${esc(sh.r.label)}</b>${sh.r.period ? ` <span class="per">${esc(sh.r.period)}</span>` : ''}`;
  if (sh.none) { box.innerHTML = `${head}<p class="note">${esc(sh.r.why || T('No data for this period'))}</p>`; return; }
  const e = sh.b.edges || [], f = (x) => E.fmt(sh.Lr, x, true);
  const items = e.length > 1 ? e.slice(0, -1).map((lo, k) => `<li><i style="background:${sh.ramp[k]}"></i>${esc(T('{lo} to {hi}', { lo: f(lo), hi: f(e[k + 1]) }))}</li>`).join('') : '';
  box.innerHTML = `${head}<ul class="cmp-classes">${items}<li><i class="nov"></i>${esc(T('No value: the map is left unshaded'))}</li></ul>
    <p class="note">${esc(T('The classes are cut from all 78 municipios for this period, so a color means the same value range in every map. Adding or removing a municipality does not change them.'))}</p>`;
}

// ── The table ───────────────────────────────────────────────────────────────
function renderTable() {
  const E = CMP.E, s = CMP.s, pos = shown(), rows = rowsNow(pos), n = pos.length, box = $('#cmpTable');
  if (!n) { box.innerHTML = `<p class="note">${esc(T('Choose a municipality to start.'))}</p>`; $('#cmpNote').textContent = ''; return; }
  if (!s.rows.length) {   // every row was removed: the page says so and offers the two ways on; it does not bring the overview back by itself
    box.innerHTML = `<div class="cmp-empty"><p><b>${esc(T('No indicator is selected.'))}</b> ${esc(T('The table is empty and the maps are not shaded.'))}</p><p><button type="button" class="btn primary" data-openpanel>${ic('grid_view')}${esc(T('Choose data'))}</button> <button type="button" class="btn" data-overview>${esc(T('Start from the overview'))}</button></p></div>`;
    $('#cmpNote').textContent = ''; return;
  }
  const kind = (r) => (r.timeType === 'window' ? T('five-year survey estimate') : r.fixed ? T('one date, not a yearly series') : '');
  const head = `<thead><tr><th scope="col" class="ind">${esc(T('Indicator'))}</th><th scope="col" class="per">${esc(T('Period'))}</th>${pos.map(k => `<th scope="col" class="num"><span class="cmp-n" aria-hidden="true">${k + 1}</span> ${esc(nameOf(s.m[k]))}</th>`).join('')}<th scope="col" class="num pr">${esc(T('Puerto Rico'))}<small>${esc(T('whole island, for reference'))}</small></th><th scope="col" class="act"><span class="sr-only">${esc(T('Change or remove'))}</span></th></tr></thead>`;
  const body = rows.map((r, ri) => {
    const cur = s.rows[ri], v = E.V[r.key], lab = r.pending ? (CMP.complete ? r.key : T('Loading…')) : r.label, onMap = same(cur, s.map);
    const maps = cur.key === CP.AREA ? '' : onMap ? `<span class="cmp-onmap">${ic('map')}${esc(T('On the maps'))}</span>` : `<button type="button" class="cmp-mapbtn" data-rowmap="${ri}" aria-label="${esc(T('Show {name} on the maps', { name: lab }))}">${ic('map')}${esc(T('Show on maps'))}</button>`;
    const norms = v ? Core.normalize.options(v).filter(o => o[0] !== 'change') : [];
    const unit = r.pending ? '' : [r.unit === '%' ? T('percent') : r.unit === '$' ? T('US dollars') : r.unit, (r.suffix || '').trim()].filter(Boolean).join(' ');
    const th = `<th scope="row" class="ind"><span class="lab">${esc(lab)}</span>${unit ? `<small class="unit">${esc(unit)}</small>` : ''}
      <span class="more">${maps}${r.dictId ? `<a class="src" href="dictionary.html${location.search}#${esc(r.dictId)}">${ic('info')}${esc(T('Definition and source'))}</a>` : r.key === CP.AREA ? `<small class="unit">${esc(T('Land only, from the Census Bureau\'s 2020 boundaries'))}</small>` : ''}
      ${norms.length > 1 ? `<label class="shown">${esc(T('Shown as'))} <select data-norm="${ri}">${norms.map(o => `<option value="${o[0]}"${o[0] === cur.norm ? ' selected' : ''}>${esc(T(o[1]))}</option>`).join('')}</select></label>` : ''}</span></th>`;
    const act = `<td class="act"><button type="button" class="icon-btn small" data-rowdel="${ri}" aria-label="${esc(T('Remove the row: {name}', { name: lab }))}">${ic('close')}</button></td>`;
    const tr = `<tr${onMap ? ' class="onmap"' : ''}>`;
    if (r.pending) return `${tr}${th}<td class="per"></td><td colspan="${n + 1}" class="none">${esc(CMP.complete ? T('This dataset could not be loaded.') : T('Loading…'))}</td>${act}</tr>`;
    if (r.status === 'none') return `${tr}${th}<td class="per">—</td><td colspan="${n + 1}" class="none">${esc(r.why)}</td>${act}</tr>`;
    const vals = r.cells.filter(c => c.status === 'value').map(c => c.value), max = vals.length && vals.every(x => x >= 0) ? Math.max(...vals) : 0;
    const cells = r.cells.map((c, k) => {
      if (c.status !== 'value') return `<td class="num miss"><span class="tag">${esc(c.text)}</span></td>`;
      const d = s.diff && k > 0 ? CP.difference(E, r, c, r.cells[0]) : null;
      return `<td class="num"><span class="v">${esc(c.text)}</span>${max > 0 ? `<span class="cmp-bar" aria-hidden="true"><span class="fill" style="width:${(100 * c.value / max).toFixed(1)}%"></span></span>` : ''}${s.diff ? `<small class="diff">${k === 0 ? esc(T('baseline')) : d ? esc(d.text) : esc(T('no difference: a value is missing'))}</small>` : ''}</td>`;
    }).join('');
    return `${tr}${th}<td class="per">${esc(r.period)}${kind(r) ? `<small>${esc(kind(r))}</small>` : ''}</td>${cells}<td class="num pr">${r.pr ? esc(r.pr.text) : `<span class="tag">${esc(T('No island figure'))}</span>`}</td>${act}</tr>`;
  }).join('');
  box.innerHTML = `<table class="cmp-table"><caption class="sr-only">${esc(T('Indicators in rows, municipalities in columns. Every value in a row is for the same period.'))}</caption>${head}<tbody>${body}</tbody></table>`;
  box.querySelectorAll('[data-norm]').forEach(el => { el.onchange = () => { const i = +el.dataset.norm, was = s.rows[i], now = { key: was.key, norm: el.value }; if (s.rows.some((r, k) => k !== i && same(r, now))) { el.value = was.norm; return say(T('That indicator is already in the table.')); } commit({ rows: s.rows.map((r, k) => (k === i ? now : r)), map: same(s.map, was) ? now : s.map, topic: null }, `[data-norm="${i}"]`); }; });
  box.querySelectorAll('[data-rowdel]').forEach(el => { el.onclick = () => { const i = +el.dataset.rowdel; choose('remove', s.rows[i], s.rows.length > 1 ? `[data-rowdel="${Math.min(i, s.rows.length - 2)}"]` : '[data-openpanel]'); }; });
  box.querySelectorAll('[data-rowmap]').forEach(el => { el.onclick = () => choose('show', s.rows[+el.dataset.rowmap], '#cmpMapInd'); });
  const notes = [T('Every value in a row is for the period in its "Period" column. A value the source does not report is written as missing: it is never filled from another year and is not a zero.')];
  if (s.diff && n > 1) notes.push(T('Differences are from {name}, the first municipality: percentage points (pp) for a percentage, the indicator\'s own unit otherwise. A larger number is not always better.', { name: nameOf(s.m[pos[0]]) }));
  if (rows.some(r => /^(crece_|prof_)/.test(r.key))) notes.push(T('CRECE (2024-25) and META-PR (2014-15 to 2018-19) are different tests. Their results are separate indicators and do not form one trend.'));
  if (CMP.failed.length) notes.push(T('Some data files did not load, so their indicators are missing here: {files}.', { files: CMP.failed.join(', ') }));
  if (narrow() && s.m.length > 2) notes.push(T('This screen shows two municipalities at a time. The CSV holds all of them.'));
  else if (n > 1) notes.push(T('The CSV has every row of this table for all the selected municipalities.'));
  $('#cmpNote').textContent = notes.join(' ');
}

// ── Over time: the indicator of the maps, one line for each municipality ────
const DASH = ['', '6 4', '2 3', '8 3 2 3'];
function renderTrend() {
  const E = CMP.E, s = CMP.s, box = $('#cmpTrend'), pos = shown(), v = s.map && E.V[s.map.key];
  if (!v || !pos.length) { box.innerHTML = ''; return; }
  const Lr = { key: v.key, norm: s.map.norm }, title = E.title(Lr, s.year);
  if (Core.time.isFixed(v)) { box.innerHTML = `<p class="note"><b>${esc(title)}</b>. ${esc(T('This dataset is a snapshot: it has one period, so there is no line over time.'))}</p>`; return; }
  const idx = pos.map(k => E.geo.ids.indexOf(s.m[k])), pts = CP.trend(E, s.map, idx), all = pts.flatMap(p => p.values).filter(x => x != null);
  if (pts.length < 2 || !all.length) { box.innerHTML = `<p class="note"><b>${esc(title)}</b>. ${esc(T('This dataset has one period.'))}</p>`; return; }
  const W = 760, H = 260, m = { l: 64, r: 28, t: 14, b: 30 }, cols = Core.palettes.SYMBOLS;
  let y0 = Math.min(...all), y1 = Math.max(...all); if (y0 === y1) { y0 -= 1; y1 += 1; } const pad = (y1 - y0) * .08; y0 -= pad; y1 += pad;
  const x0 = pts[0].year, x1 = pts[pts.length - 1].year, X = (y) => m.l + (y - x0) / (x1 - x0 || 1) * (W - m.l - m.r), Y = (x) => H - m.b - (x - y0) / (y1 - y0) * (H - m.t - m.b);
  const f = (x) => E.fmt(Lr, x, true), ticks = [y0 + pad, (y0 + y1) / 2, y1 - pad], xl = pts.length > 8 ? [pts[0], pts[Math.floor(pts.length / 2)], pts[pts.length - 1]] : pts;
  const lines = pos.map((k, c) => {
    // a line is drawn only between two years that both have a value: a missing year breaks it
    let d = '', pen = false; const dots = [];
    pts.forEach(p => { const x = p.values[c]; if (x == null) { pen = false; return; } d += (pen ? 'L' : 'M') + X(p.year).toFixed(1) + ' ' + Y(x).toFixed(1); pen = true; dots.push(`<circle cx="${X(p.year).toFixed(1)}" cy="${Y(x).toFixed(1)}" r="3" fill="${cols[c % cols.length]}"><title>${esc(nameOf(s.m[k]))} · ${esc(p.label)}: ${esc(E.fmt(Lr, x))}</title></circle>`); });
    return `<path d="${d}" fill="none" stroke="${cols[c % cols.length]}" stroke-width="2.2" stroke-dasharray="${DASH[c % DASH.length]}"/>${dots.join('')}`;
  }).join('');
  const key = pos.map((k, c) => `<li><svg width="34" height="10" aria-hidden="true"><line x1="0" y1="5" x2="34" y2="5" stroke="${cols[c % cols.length]}" stroke-width="2.2" stroke-dasharray="${DASH[c % DASH.length]}"/></svg><span class="cmp-n" aria-hidden="true">${k + 1}</span> ${esc(nameOf(s.m[k]))}</li>`).join('');
  const gaps = pts.some(p => p.values.some(x => x == null));
  box.innerHTML = `<p class="cmp-trendh"><b>${esc(title)}</b></p><ul class="cmp-key">${key}</ul>
    <svg class="cmp-chart" viewBox="0 0 ${W} ${H}" role="img" aria-label="${esc(T('Line chart: {name}, by year, one line for each municipality. The table after it has the same values.', { name: title }))}">
      ${ticks.map(t => `<line class="g" x1="${m.l}" x2="${W - m.r}" y1="${Y(t).toFixed(1)}" y2="${Y(t).toFixed(1)}"/><text class="t" x="${m.l - 8}" y="${(Y(t) + 4).toFixed(1)}" text-anchor="end">${esc(f(t))}</text>`).join('')}
      ${xl.map(p => `<text class="t" x="${X(p.year).toFixed(1)}" y="${H - 8}" text-anchor="middle">${esc(p.label)}</text>`).join('')}${lines}</svg>
    <p class="note">${esc(T('One scale for every line.'))} ${gaps ? esc(T('A year with no value breaks the line: nothing is estimated between years.')) : ''}</p>
    <details class="cmp-trendtable"><summary>${esc(T('The same values as a table'))}</summary><div class="cmp-tablewrap"><table class="cmp-table"><thead><tr><th scope="col">${esc(T('Period'))}</th>${pos.map(k => `<th scope="col" class="num">${esc(nameOf(s.m[k]))}</th>`).join('')}</tr></thead><tbody>${pts.map(p => `<tr><th scope="row">${esc(p.label)}</th>${p.values.map(x => (x == null ? `<td class="num miss"><span class="tag">${esc(T('Not reported'))}</span></td>` : `<td class="num">${esc(E.fmt(Lr, x))}</td>`)).join('')}</tr>`).join('')}</tbody></table></div></details>`;
}

function render() {
  renderPlaces(); renderControls(); renderPanel(); renderMaps(); renderLegend(); renderTable(); renderTrend();
  document.title = (CMP.s.m.length ? CMP.s.m.map(nameOf).join(' · ') + ' · ' : '') + T('Compare municipalities · PR Data Observatory');
  if (CMP.focus) { const el = document.querySelector(CMP.focus); if (el && !el.disabled) el.focus({ preventScroll: true }); CMP.focus = null; }   // the keyboard stays where the person was
  if (typeof CmpBrief !== 'undefined') CmpBrief.sync();   // the brief (js/compare_brief.js) shows what the page holds now
  else if (CMP_BRIEF.start) briefLib().then(() => CmpBrief.sync(), () => { CMP_BRIEF.start = false; });   // a link to a brief: its code is fetched, then it is drawn
}

boot().catch(e => { $('#cmpStatus').textContent = T('The comparison could not load its data ({error}). Check your connection and reload the page.', { error: e.message }); });
