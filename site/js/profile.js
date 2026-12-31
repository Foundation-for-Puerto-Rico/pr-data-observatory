/* PR Data Observatory: area profiles (profile.html?area=72127, plan B5; docs/workbench.md).
   One page for each municipio: every dataset the Economy tab holds (the same files and engine: js/core/datasets.js), grouped by the registry's fields (catalog.json and the domain of each entry, catalog_domains.json; the full index, catalog_index.json, loads only when the chat needs it), each with its
   latest value and margin of error, the value a shaded map compares (per resident, per km² or a share), its rank among the 78 municipios, Puerto Rico's value and its trend;
   five similar municipios (by population and density) and a small locator map. Text goes through T / Tn / Th (docs/i18n.md).
   The page is drawn twice (docs/performance.md): first with the files of its first field (Housing) and of the similar municipios, then, once the other files of
   js/core/datasets.js have arrived, with every dataset. tests/profile_first.test.js checks that the first field is the same both times. */

const P = { E: Core.engine.create(), rows: [], area: null, complete: false, y: null, off: 0 };   // y: the year the page was opened for (?y=2019, the year of the map or the comparison it came from), or null for each dataset's latest
/** The year in the address, or null: four digits, nothing else. A year no dataset has gives a page that says so; it is never moved to another year. */
const yearAsked = () => { const y = new URLSearchParams(location.search).get('y') || ''; return /^(19|20)\d\d$/.test(y) ? +y : null; };
const yq = () => (P.y == null ? '' : '&y=' + P.y);
const getJson = (path) => fetchJson(path);
const FIRST = ['econ', 'hous', 'popu', 'commuting', 'netmig', 'expo', 'facilities', 'conditions'];   // names in Core.datasets.FILES
const LEFT_OUT = ['wcrp', 'pepage'];   // wcrp: barrio values only (WCRP vulnerability ranks), so no municipio has one; pepage: the yearly age estimates (pep_age.py) would add 37 KB to the profile's first load for a field the survey's age groups already fill: the profile does not fetch them

async function profLoad() {
  const [meta, muni, fc, catalog, doms, first] = await Promise.all([...['data/meta.json', 'data/municipalities.json', 'data/municipios.geojson', 'data/catalog.json', 'data/catalog_domains.json'].map(getJson), Core.datasets.fetchFiles(getJson, FIRST)]);
  P.regions = await getJson('data/geo/regions.json').then(d => d.regions, () => []);   // the regions of profile.html?region= (regions.py); without the file the page offers only municipios
  P.districts = await getJson('data/geo/districts.json').then(d => d.districts.map(x => ({ ...x, plan: d.plan_of })), () => []);   // the legislative districts of profile.html?district= (district_view.py; decision 127)
  Object.assign(P, { meta, muni, fc, catalog, year: +((meta.generated_at || '').slice(0, 4)) || 2026, docs: first.docs, failed: first.failed });
  Core.datasets.apply(P.E, P.docs, muni, P.year);
  P.domainOf = new Map(Object.entries(doms.domain_of).flatMap(([d, ids]) => ids.map(id => [id, d || null])));   // catalog.py writes it from the index (catalog_index.json), which the chat fetches on first use (common.js withIndex)
  P.domains = catalog.domains.filter(d => !d.parent).sort((a, b) => a.order - b.order);
  P.parent = new Map(catalog.domains.map(d => [d.id, d.parent || d.id]));
}

/** The other files, after the first drawing; then every dataset is added again, in the order of js/core/datasets.js, and the page is drawn again. */
async function profRest() {
  const rest = await Core.datasets.fetchFiles(getJson, Core.datasets.FILES.map(f => f.name).filter(n => !FIRST.includes(n) && !LEFT_OUT.includes(n)));
  const X = Core.engine.create();
  Core.datasets.apply(X, { ...P.docs, ...rest.docs }, P.muni, P.year);
  Object.assign(P, { E: X, failed: [...P.failed, ...rest.failed], complete: true });
  draw();
}

/** The first of two places side by side: the page's region or district, or its municipio in the same form. */
const firstPlace = () => { const n = E().geo.names[P.area]; return P.reg || { id: geoidOf(P.area), kind: 'muni', ids: [geoidOf(P.area)], name: { en: n, es: n } }; };
/** The page's place: a region (profile_region.js) or a municipio, alone or beside a region or district (profile_compare.js). */
const draw = () => {
  const vs = P.vs && P.vsOk; vsMenu();
  document.body.classList.toggle('pf-two', !!vs);   // the link to the map and the tourism block are of one place: css/profile.css leaves them out
  if (vs) { profNews(null); cmpLink(); ProfCompare.render(firstPlace(), P.vs, regionCtx()); } else { if (P.reg) { profNews(null); ProfRegion.render(P.reg, regionCtx()); } else render(P.area); tourism(); }   // the news pilot is of one municipio: hidden for a region and for two places
  find();
};
/** The "Compare with" menu: every other region and district (docs/regions.md), for a municipio those it is in first. The comparison is loaded the first time one is chosen. */
function vsMenu() {
  const sel = $('#pVs'); $('#pVsBox').hidden = false;
  sel.innerHTML = `<option value="">${esc(P.reg ? T('Another region or district…') : T('A region or district…'))}</option>` + areaGroups(firstPlace());
  sel.value = P.vs ? (P.vs.w ? 'd:' : 'r:') + P.vs.id : '';
}
function vsLoad() {
  const js = (src) => new Promise((ok, fail) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => { s.remove(); fail(new Error(src)); }; document.head.append(s); });
  return P.vsP || (P.vsP = Promise.all([I18N.load('regioncompare'), js('js/core/mapby.js?v=1'), js('js/profile_compare.js?v=5')]).then(() => { P.vsOk = true; }, e => { P.vsP = null; throw e; }));
}
/** Compares the page's place with `reg` (null: with none) and keeps it in the address (vs=). */
function compareWith(reg) {
  const a = firstPlace(); P.vs = reg && reg.id !== a.id && !sameArea(reg, a) ? reg : null;
  const u = new URL(location.href); if (P.vs) u.searchParams.set('vs', P.vs.id); else u.searchParams.delete('vs'); history.replaceState(null, '', u);
  if (!P.vs || P.vsOk) { draw(); return; }
  draw(); vsLoad().then(draw, () => { P.notice = T('The comparison could not be loaded. Check your connection and choose the second place again.'); P.vs = null; draw(); P.notice = ''; });
}
/** The place a value of the menus names: 'r:ersv', 'd:rd-27', 'r:custom'. */
const placeOf = (val) => (val === 'r:custom' ? P.own : val.startsWith('r:') ? P.regions.find(r => r.id === val.slice(2)) : P.districts.find(d => d.id === val.slice(2))) || null;
/** Two regions of the same whole municipios (the Eastern Region and Porta del Mar) have the same figures: nothing to compare. So do a municipio and a district inside it, whose
    figures are the municipio's by its share of residents: every rate is the same. */
const sameArea = (a, b) => ((!a.w && !b.w) || a.kind === 'muni' || b.kind === 'muni') && a.ids.length === b.ids.length && a.ids.every(g => b.ids.includes(g));
/** The regions and the districts as groups of a menu. With `beside`, the places to compare with it: not itself, and one of the same municipios cannot be chosen. */
function areaGroups(beside) {
  const lg = I18N.lang === 'es' ? 'es' : 'en', name = (r) => (r.kind === 'house' ? (r.place ? T('District {n} · {place}', { n: r.n, place: r.place[lg] || r.place.en }) : T('District {n}', { n: r.n })) : r.name[lg] || r.name.en);
  const opt = (r) => { const same = beside && sameArea(r, beside); return `<option value="${r.w ? 'd:' : 'r:'}${esc(r.id)}"${same ? ' disabled' : ''}>${esc(same ? T(r.w ? '{name} (inside the municipality: the same rates)' : '{name} (the same municipios)', { name: name(r) }) : name(r))}</option>`; };
  const mine = beside && beside.kind === 'muni' ? [...P.regions, ...P.districts].filter(r => r.ids.includes(beside.id)) : [], inside = (r) => mine.includes(r);
  const group = (label, list) => { const l = list.filter(r => !beside || (r.id !== beside.id && !inside(r))); return l.length ? `<optgroup label="${esc(label)}">${l.map(opt).join('')}</optgroup>` : ''; };
  return (mine.length ? `<optgroup label="${esc(T('Where {name} is', { name: beside.name.en }))}">${mine.map(opt).join('')}</optgroup>` : '')
    + group(T('Regions'), P.regions) + group(T('Senatorial districts'), P.districts.filter(d => d.kind === 'senate')) + group(T('Representative districts'), P.districts.filter(d => d.kind === 'house'));
}
/** The tourism supply block under the title (js/profile_tourism.js; decision 131, step 6): a municipio, a tourism region or the Eastern Region. */
const tourism = () => window.ProfTourism && ProfTourism.show($('#pTourism'), P.reg ? { reg: P.reg } : { id: geoidOf(P.area), name: E().geo.names[P.area] }, { T, Tn, fmt, esc, lang: I18N.lang === 'es' ? 'es' : 'en' });
const dnameOf = (id) => { const d = P.catalog.domains.find(x => x.id === id); return d ? I18N.name(d) : T('Other'); };
const regionCtx = () => ({ X: E(), prIdx: pr(), P, dname: dnameOf, spark, head, groupRow, year: P.y, yearNote, yearMenu, lang: I18N.lang === 'es' ? 'es' : 'en' });

const E = () => P.E;
const pr = () => P.E.geo.pr;
function geoidOf(i) { return P.E.geo.ids[i]; }

/** The five municipios most like place i: nearest on the logarithms of population and of residents per km², each put on z-scores (Core.stats.peers). */
function peersOf(i) {
  const r = E().values('population', {}); if (!r) return { list: [], year: null };
  const pop = r.values, area = E().geo.area, lg = (x) => x > 0 ? Math.log(x) : null;
  return { list: Core.stats.peers(i, [pop.map(lg), pop.map((x, k) => area[k] ? lg(x / area[k]) : null)], pr(), 5), year: r.year };
}

/** Series where an empty latest year means "the municipio did not report it": the Comptroller's municipal finance and staff series (muni_*).
    Only these fall back to the place's latest reported year. Elsewhere an empty year means something else (no FEMA money that year, a figure
    the federal statistics agency withheld), and an older year would read as the current one, so the row is left out as before. */
const UNREPORTED_GAP = /^muni_/;

/** One row of a dataset for place i, or null when the place has no value and the dataset gives no meaning to an empty place. */
function rowOf(v, i) {
  const X = E(), L0 = { key: v.key, norm: 'value' }; let raw = X.values(v.key, P.y == null ? {} : { year: P.y }); if (!raw) return null;
  if (P.y != null && raw.year !== P.y) return { off: true, v };   // a year was asked for and this dataset has no figure for it: counted in the note, never shown with another year's value
  const miss = raw.values[i] == null ? X.missing(L0, i) : null;
  if (P.y == null && raw.values[i] == null && !miss && !v.static && UNREPORTED_GAP.test(v.key)) {   // a series where an empty year means the municipio did not report it: the latest year this place has a value, and the row says that year
    for (const y of v.ys.filter(y => y < raw.year).reverse()) { const a = X.values(v.key, { year: y }); if (a && a.year === y && a.values[i] != null) { raw = a; break; } }
  }
  const val = raw.values[i];
  if (val == null && !miss) return null;
  const n = Core.normalize.defaultNorm(v, 'fill'), L = { key: v.key, norm: n }, cmp = n === 'value' ? raw : X.values(v.key, { norm: n, year: raw.year });
  const moe = X.moe(L0, raw.year), rk = cmp ? Core.stats.rank(cmp.values, i, pr()) : null;
  const trend = v.static ? null : v.ys.slice(-15).map(y => { const a = X.calc(L, y); return a ? [y, a[i]] : [y, null]; }).filter(p => p[1] != null);
  const dom = P.parent.get(P.domainOf.get(X.dictId(v.key))) || 'other';
  return { v, L, L0, dom, year: raw.year, chip: X.chip(L0, { y: raw.year, exact: true }), val, miss, moe: moe ? moe[i] : null, norm: n, cmp: cmp ? cmp.values[i] : null, prv: cmp ? cmp.values[pr()] : null, rk, trend };
}

function spark(t, L) {
  if (!t || t.length < 2) return '';
  const xs = t.map(p => p[0]), ys = t.map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), w = 110, h = 26;
  const X = (x) => 3 + (x - x0) / ((x1 - x0) || 1) * (w - 6), Y = (y) => h - 3 - (y - y0) / ((y1 - y0) || 1) * (h - 6);
  const lab = T('Trend from {from} ({a}) to {to} ({b})', { from: xs[0], a: E().fmt(L, ys[0]), to: xs[xs.length - 1], b: E().fmt(L, ys[ys.length - 1]) });
  return `<svg class="pf-spark" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(lab)}"><title>${esc(lab)}</title><polyline fill="none" stroke="#205D7B" stroke-width="1.6" points="${t.map(p => `${X(p[0]).toFixed(1)},${Y(p[1]).toFixed(1)}`).join(' ')}"/><circle cx="${X(xs[xs.length - 1]).toFixed(1)}" cy="${Y(ys[ys.length - 1]).toFixed(1)}" r="2.4" fill="#205D7B"/></svg>`;
}

/** The municipio's local news, December 2026 pilot (js/news.js, docs/municipal-news-pilot.md): scripts, styles, Spanish and data load after the page's own; a region has none. */
let newsP;
function profNews(i) {
  const el = $('#news'); if (!el) return;
  el.hidden = i == null; if (i == null) return;
  const js = (src) => new Promise((ok, fail) => { const s = document.createElement('script'); s.src = src; s.onload = ok; s.onerror = () => { s.remove(); fail(new Error(src)); }; document.body.appendChild(s); });
  newsP = newsP || Promise.all([I18N.load('news'), js('js/core/news.js?v=1').then(() => js('js/news.js?v=2'))]).catch(e => { newsP = null; throw e; });
  newsP.then(() => { if (P.area === i && !el.hidden) News.panel(el, geoidOf(i), E().geo.names[i], { mode: 'full' }).then(() => { if (location.hash === '#news' && !P.newsSeen) { P.newsSeen = true; el.scrollIntoView(); } }); }, () => { el.hidden = true; });
}
/** The columns of a table. Each group of datasets opens with a row that names the group and the columns, and that row stays under the search box while its
    datasets scroll (css/profile.css). The table's own head is for screen readers, which would otherwise hear the names once per group. cols: [name, number?]. */
const head = (cols) => `<thead><tr><th scope="col"><span class="sr-only">${esc(T('Dataset'))}</span></th>${cols.map(([c]) => `<th scope="col"><span class="sr-only">${esc(c)}</span></th>`).join('')}</tr></thead>`;
const groupRow = (g, cols) => `<tr class="pf-g"><th scope="rowgroup">${esc(T(g))}</th>${cols.map(([c, num]) => `<td${num ? ' class="num"' : ''}><span aria-hidden="true">${esc(c)}</span></td>`).join('')}</tr>`;

/** The search box over the tables: keeps the rows whose dataset, group or field has every word typed (accents and capitals do not count), and hides the
    groups, fields and links of the side menu left with none. It runs again after each drawing, so the search stays when the place or the year changes. */
function find() {
  const box = $('#pFind'), words = norm(box.value).split(/\s+/).filter(Boolean), all = document.querySelectorAll('#pSections .pf-sec'); let n = 0, total = 0;
  all.forEach(sec => {
    const field = norm(sec.querySelector('h2').firstChild.textContent); let k = 0;
    sec.querySelectorAll('tbody').forEach(tb => {
      const group = norm(tb.querySelector('.pf-g th').textContent); let shown = 0;
      tb.querySelectorAll('tr:not(.pf-g)').forEach(tr => {
        const text = `${field} ${group} ${norm(tr.querySelector('th').textContent)}`, on = words.every(w => text.includes(w));
        tr.hidden = !on; total++; if (on) shown++;
      });
      tb.hidden = !shown; k += shown;
    });
    sec.hidden = !k; n += k;
    const a = document.querySelector(`#profNav a[href="#${sec.id}"]`); if (a) { a.hidden = !k; a.querySelector('small').textContent = k; }
    sec.querySelector('h2 small').textContent = Tn(k, '{n} dataset', '{n} datasets');
  });
  $('#pFound').textContent = !words.length ? '' : !P.complete ? T('Loading the other fields…') : n ? T('{n} of {total} datasets', { n: fmt(n), total: fmt(total) }) : T('No dataset has those words. Try a shorter word.');
  fits();
}
/** How the tables are laid out (css/profile.css). When all fit the page's width they stay tables (fits). When one is wider, all are stacked: the dataset's name and its trend on
    one line and its values under them, in columns as wide as the page, so nothing scrolls sideways. In both, the row of the group being read stays under the search
    box, whose height changes when its count goes to a second line. The roles keep a stacked table a table for screen readers. */
const ROLES = { TABLE: 'table', THEAD: 'rowgroup', TBODY: 'rowgroup', TR: 'row', TD: 'cell' };
function fits() {
  const all = [...document.querySelectorAll('#pSections .tbl-wrap')];
  all.forEach(w => w.classList.remove('stack'));
  const ok = all.every(w => w.scrollWidth <= w.clientWidth + 1);   // one layout for the whole page
  all.forEach(w => {
    w.classList.toggle('fits', ok); w.classList.toggle('stack', !ok);
    if (ok || w.dataset.roles) return;
    w.dataset.roles = '1'; w.style.setProperty('--pf-cols', w.querySelectorAll('thead th').length - 2);   // without the name and the trend
    w.querySelectorAll('table, thead, tbody, tr, td, th').forEach(e => e.setAttribute('role', ROLES[e.tagName] || (e.closest('thead') ? 'columnheader' : 'rowheader')));
  });
  $('#pSections').style.setProperty('--pf-find', $('#pFindBar').offsetHeight + 'px');
}
/** Typing far down the list brings its start back under the box: the rows that match may all be above. */
function findTyped() {
  find();
  const bar = $('#pFindBar').getBoundingClientRect(), top = $('#pSections').getBoundingClientRect().top;
  if (top < bar.bottom - 1) window.scrollBy(0, top - bar.bottom - 8);
}

/** "Compare municipalities": of a municipio's page only. */
function cmpLink() {
  $('#pCmp').hidden = !!P.reg; if (P.reg) return;
  $('#pCmp').href = 'compare.html' + location.search.replace(/[?&](area|region|vs|brief|y)=[^&]*/g, '').replace(/^&/, '?') + '#m=' + geoidOf(P.area) + yq();   // this municipality first, in the year of this page; the comparison asks for the second (docs/municipality-focus.md)
}

function render(i) {
  const X = E(), name = X.geo.names[i], m = P.muni[name] || {}, peers = peersOf(i);
  P.area = i;
  profNews(i);
  document.title = T('{name} · Area profile · PR Data Observatory', { name });
  $('#pTitle').textContent = name;
  $('#pLede').textContent = T('{region} · {pop} residents (Census 2020) · {area} km² of land · code {geoid}', { region: m.region || '', pop: fmt(m.population_2020 || 0), area: fmt(m.land_km2 || 0), geoid: geoidOf(i) });
  $('#pMap').href = 'index.html#' + encodeURIComponent(name);
  $('#pArea').value = String(i); P.reg = null; cmpLink();
  const strong = new Set([i]), fills = X.geo.names.slice(0, pr()).map((_, k) => k === i ? '#205D7B' : peers.list.some(p => p.i === k) ? '#8FCAE8' : '#E6E6E6');
  P.paths = P.paths || Core.minimap.project(P.fc, X.geo.names.slice(0, pr()), 600);
  $('#pMapFig').innerHTML = Core.minimap.svg(P.paths, fills, { label: T('Map of Puerto Rico with {name} and its five similar municipios marked', { name }), strong, titles: X.geo.names.slice(0, pr()) })
    + `<div class="mm-legend"><span><i style="background:#205D7B"></i>${esc(name)}</span><span><i style="background:#8FCAE8"></i>${esc(T('Similar municipios'))}</span></div>`;
  $('#pPeers').innerHTML = `<h2>${esc(T('Similar municipios'))}</h2>${peers.list.length ? `<ol>${peers.list.map(p => `<li><a href="profile.html?area=${geoidOf(p.i)}${yq()}">${esc(X.geo.names[p.i])}</a></li>`).join('')}</ol>` : `<p class="note">${esc(T('Not available: the population figures did not load.'))}</p>`}<p class="note">${esc(T('The five municipios nearest to {name} in population and in residents per km² ({year}): both on a log scale, put on z-scores across the 78 municipios, and compared by straight-line distance. Similar in size and density, not in every way.', { name, year: peers.year || '' }))}</p>`;
  // rows, grouped by field and then by the dataset's group
  const made = X.list().map(v => rowOf(v, i)).filter(Boolean);
  P.rows = made.filter(r => !r.off); P.off = made.length - P.rows.length; yearMenu();
  const byDom = new Map(); P.rows.forEach(r => { if (!byDom.has(r.dom)) byDom.set(r.dom, []); byDom.get(r.dom).push(r); });
  const all = [...P.domains.map(d => d.id).filter(id => byDom.has(id)), ...[...byDom.keys()].filter(k => !P.domains.some(d => d.id === k))], order = P.complete ? all : all.slice(0, 1);   // before the other files arrive: the first field
  const dname = (id) => { const d = P.catalog.domains.find(x => x.id === id); return d ? I18N.name(d) : T('Other'); };
  const cell = (r) => {
    const val = r.val == null ? `<span class="pf-miss">${esc(r.miss)}</span>` : `${esc(X.fmt(r.L0, r.val))}${r.moe != null ? ` <small class="moe">± ${esc(X.fmt(r.L0, r.moe))}</small>` : ''}`;
    const same = r.norm === 'value', cmp = r.cmp == null ? '—' : same ? '' : esc(X.fmt(r.L, r.cmp));
    return `<tr><th scope="row">${esc(T(r.v.label))}<small>${esc(r.chip)}</small></th><td class="num">${val}</td><td class="num">${same ? '' : `${cmp}<small>${esc(X.normLabel(r.L))}</small>`}</td><td class="num">${r.rk ? esc(T('#{rank} of {n}', r.rk)) : '—'}</td><td class="num">${r.prv == null ? '—' : esc(X.fmt(r.L, r.prv))}</td><td>${spark(r.trend, r.L)}</td></tr>`;
  };
  const cols = [[T('Value'), 1], [T('As a shaded map compares it'), 1], [T('Rank among the 78'), 1], [T('Puerto Rico'), 1], [T('Trend')]];
  $('#pSections').innerHTML = order.map(id => {
    const rows = byDom.get(id), groups = new Map(); rows.forEach(r => { const g = r.v.group; if (!groups.has(g)) groups.set(g, []); groups.get(g).push(r); });
    return `<section class="d-block pf-sec" id="dom-${esc(id)}" aria-labelledby="h-${esc(id)}"><h2 id="h-${esc(id)}">${esc(dname(id))} <small>${esc(Tn(rows.length, '{n} dataset', '{n} datasets'))}</small></h2>
      <div class="tbl-wrap" tabindex="0" role="region" aria-label="${esc(T('{field}: datasets for {name}, scrollable', { field: dname(id), name }))}"><table class="pt pf-tbl">${head(cols)}
      ${[...groups].map(([g, rs]) => `<tbody>${groupRow(g, cols)}${rs.map(cell).join('')}</tbody>`).join('')}</table></div></section>`;
  }).join('') + (P.complete ? '' : `<p class="note pf-wait" role="status">${esc(T('Loading the other fields…'))}</p>`);
  $('#profNav').innerHTML = `<h2 class="side-h">${esc(T('On this page'))}</h2>` + order.map(id => `<a href="#dom-${esc(id)}">${esc(dname(id))} <small>${byDom.get(id).length}</small></a>`).join('');
  const left = X.list().length - made.length;
  if (!P.complete) { $('#pNote').textContent = P.notice || ''; return; }   // the rest of the note counts every dataset
  $('#pNote').textContent = [P.notice || '', yearNote(), T('Rank 1 is the highest value among the municipios that have one; it says where {name} stands, not whether that is good. The rank, Puerto Rico\'s value and the trend use the same measure as a shaded map: counts per 1,000 residents, dollar totals per resident, shares as they are.', { name }),
    left ? Tn(left, '{n} dataset has no value for this municipio and is left out.', '{n} datasets have no value for this municipio and are left out.') : '',
    P.failed.length ? T('Some data did not load, so some datasets are missing. Reload the page to try again.') : ''].filter(Boolean).join(' ');
}

/** What the page says about its year, first in the note: the year asked for and how many datasets have no figure for it. With no year, nothing. */
function yearNote() {
  if (P.y == null) return '';
  return T('Year {year}: each figure is the one its source gives for {year}, and the rank and Puerto Rico\'s value are of that year too.', { year: P.y }) + ' '
    + (P.off ? Tn(P.off, '{n} dataset has no figure for {year} and is left out; choose "Latest available" to see it.', '{n} datasets have no figure for {year} and are left out; choose "Latest available" to see them.', { n: P.off, year: P.y }) : '');
}
/** The Period menu: "Latest available" and every year a dataset has. Choosing one rewrites the address (y=) and draws the page again. */
function yearMenu() {
  const sel = $('#pYear'); if (!sel) return;
  const ys = [...new Set(E().list().flatMap(v => v.ys || []))].sort((a, b) => b - a);
  if (P.y != null && !ys.includes(P.y)) ys.unshift(P.y);
  sel.innerHTML = `<option value="">${esc(T('Latest available'))}</option>` + ys.map(y => `<option value="${y}">${y}</option>`).join('');
  sel.value = P.y == null ? '' : String(P.y);
  sel.onchange = () => { P.y = sel.value ? +sel.value : null; const u = new URL(location.href); if (P.y == null) u.searchParams.delete('y'); else u.searchParams.set('y', P.y); history.replaceState(null, '', u); draw(); };
}

function csv() {
  const X = E(), i = P.area, name = X.geo.names[i];
  const head = [T('Field'), T('Group'), T('Dataset'), T('Year'), T('Value'), T('Margin of error'), T('Compared as'), T('Compared value'), T('Rank among the 78'), T('Puerto Rico')];
  const dn = (id) => { const d = P.catalog.domains.find(x => x.id === id); return d ? I18N.name(d) : T('Other'); };
  const rows = P.rows.map(r => [dn(r.dom), T(r.v.group), T(r.v.label), r.chip, r.val, r.moe, X.normLabel(r.L), r.cmp, r.rk ? r.rk.rank : null, r.prv]);
  saveFile({ name: `pr_profile_${geoidOf(i)}_${norm(name).replace(/\W+/g, '_')}${P.y == null ? '' : '_' + P.y}.csv`, rows: [head, ...rows], from: X.from(P.rows.map(r => r.v.key)), blank: X.blanks(P.rows.map(r => r.v.key)) });
}

async function profInit() {
  $('#pFind').oninput = findTyped; window.addEventListener('resize', fits);
  try { await profLoad(); } catch (e) { $('#pTitle').textContent = T('The profile could not be loaded'); $('#pLede').textContent = T('The data did not load ({error}). Check your connection and reload the page.', { error: e.message }); return; }
  $('#snapshotLabel').innerHTML = `<b>${esc(snapshotLabel(P.meta.label))}</b>`;
  const X = E(), names = X.geo.names.slice(0, pr());
  $('#pArea').innerHTML = areaGroups() +
    `<optgroup label="${esc(T('Municipalities'))}">${names.map((n, i) => ({ n, i })).sort((a, b) => a.n.localeCompare(b.n, 'es')).map(o => `<option value="${o.i}">${esc(o.n)}</option>`).join('')}</optgroup>`;
  P.y = yearAsked();
  const want = new URLSearchParams(location.search).get('area') || '', at = X.geo.ids.indexOf(want);
  const i = at >= 0 && at < pr() ? at : X.placeIndex('San Juan');
  if (want && at < 0) P.notice = T('There is no municipio with the code {code}; showing San Juan.', { code: want });   // render() puts it first in the note under the title
  const wantReg = new URLSearchParams(location.search).get('region'), reg = wantReg && P.regions.find(r => r.id === wantReg);
  if (wantReg && !reg) P.notice = T('There is no region with the code {code}; showing San Juan.', { code: wantReg });
  const wantDist = !reg && new URLSearchParams(location.search).get('district'), dist = wantDist && P.districts.find(d => d.id === wantDist);
  if (wantDist && !dist) P.notice = T('There is no legislative district with the code {code}; showing San Juan.', { code: wantDist });
  // a region of the visitor's own (Study areas › Build my region, GIS tools step 4): profile.html?ids=72029,72037,... (two or more municipio codes), pooled the same way
  const wantIds = !reg && !dist && new URLSearchParams(location.search).get('ids'), mine = wantIds ? [...new Set(wantIds.split(',').filter(g => { const k = X.geo.ids.indexOf(g); return /^72\d{3}$/.test(g) && k >= 0 && k < pr(); }))].sort() : [];
  const own = mine.length >= 2 ? { id: 'custom', kind: 'custom', ids: mine, names: mine.map(g => names[X.geo.ids.indexOf(g)]),
    name: { en: T('Your region of {n} municipios', { n: mine.length }), es: T('Your region of {n} municipios', { n: mine.length }) },
    source: { en: T('municipios chosen in Build my region'), es: T('municipios chosen in Build my region') } } : null;
  if (wantIds && !own) P.notice = T('A region needs two or more municipio codes; showing San Juan.');
  if (own) $('#pArea').insertAdjacentHTML('afterbegin', `<option value="r:custom">${esc(own.name.en)}</option>`);
  P.own = own;
  const wantVs = new URLSearchParams(location.search).get('vs'), vs = wantVs && (P.regions.find(r => r.id === wantVs) || P.districts.find(d => d.id === wantVs));
  if (wantVs && !vs) P.notice = [P.notice, T('There is no region or district with the code {code} to compare with.', { code: wantVs })].filter(Boolean).join(' ');
  P.area = i; P.reg = reg || dist || own || null; if (vs && P.reg && sameArea(vs, P.reg)) P.notice = T('The two places have the same municipios, so there is nothing to compare.');
  if (vs) compareWith(vs); else draw(); if (P.reg) $('#pArea').value = (P.reg.w ? 'd:' : 'r:') + P.reg.id;
  $('#pArea').onchange = e => {
    const val = e.target.value, u = new URL(location.href), q = u.searchParams; P.notice = '';
    ['area', 'region', 'district', 'ids'].forEach(k => q.delete(k));
    P.reg = /^[rd]:/.test(val) ? placeOf(val) : null;
    if (!P.reg) { P.area = +val; q.set('area', geoidOf(P.area)); } else if (P.reg === P.own) q.set('ids', P.own.ids.join(',')); else q.set(P.reg.w ? 'district' : 'region', P.reg.id);
    history.replaceState(null, '', u); compareWith(P.vs); window.scrollTo(0, 0);
  };
  $('#pVs').onchange = e => { P.notice = ''; compareWith(e.target.value ? placeOf(e.target.value) : null); };
  $('#pCsv').onclick = async () => {   // the file holds every dataset: wait for the other files
    if (!P.complete) {
      const btn = $('#pCsv'), lbl = btn.lastChild, text = lbl.textContent;
      btn.disabled = true; lbl.textContent = T('Preparing the download…');
      try { await P.rest; } catch { return; } finally { btn.disabled = false; lbl.textContent = text; }
    }
    if (P.vs && P.vsOk) ProfCompare.csv(firstPlace(), P.vs, regionCtx()); else if (P.reg) ProfRegion.csv(P.reg, regionCtx()); else csv();
  };
  P.rest = profRest().catch(e => { const w = $('#pSections .pf-wait'); if (w) w.textContent = T('The data did not load ({error}). Check your connection and reload the page.', { error: e.message }); throw e; });
  P.rest.catch(() => {});   // the note says it; the CSV button waits on P.rest
}
profInit();
