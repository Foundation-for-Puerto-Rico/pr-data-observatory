/* PR Data Observatory: two regions or legislative districts, or a municipio and one of them, side by side (profile.html?region=ersv&vs=reg-mar, ?area=72003&vs=reg-sol-norte; docs/regions.md). Loaded by profile.js the first time a
   second place is chosen ("Compare with"), after core/mapby.js; it uses the engine and helpers of profile.js and the rules of profile_region.js.
   Every row has one year for both places: the year the profile would show (the dataset's latest, or the page's year). Each place shows
     its own value, made as its profile makes it (ProfRegion.agg, with the same mark: Σ ⊕ ≈ Σ* ⊕*) and, for a count or a dollar total,
     the same figure as a shaded map compares it (per 1,000 residents, per resident, per km², a share…: Core.normalize.defaultNorm, Core.mapby.value).
   A municipio is not built from parts: it shows its published figure, with its margin and no mark, and the figure a shaded map shows for it.
   The difference is the first place minus the second, in the measure that can be compared: a bigger region has more of everything, so counts are never subtracted.
   It has a margin of error only when both values have one, are shares as published, and share no municipio. The trend has one line for each place, in that measure. */
const ProfCompare = (() => {
  'use strict';
  const COLOR = ['var(--color-primary-dark)', '#E66101'], BOTH = '#F2C14E';

  /** A place as indexes of the engine and the part of each municipio in it (1 for a region's; a district's share of its residents). `one`: the index of a municipio that is the whole place. */
  function place(X, reg) {
    const at = reg.ids.map((g, k) => [X.geo.ids.indexOf(g), reg.w ? reg.w[k] : 1]).filter(([i]) => i >= 0 && i < X.geo.pr), part = new Map(at);
    return { reg, one: reg.kind === 'muni' && at.length ? at[0][0] : null, M: at.map(([i]) => i), w: at.map(([, w]) => w), wt: (i) => (part.has(i) ? part.get(i) : 1), has: (i) => part.has(i) };
  }
  /** The municipios in both places, and whether their people count twice: two districts of one chamber split a municipio and share nobody. */
  function shared(a, b) {
    return { ids: a.M.filter(b.has), twice: !(a.reg.w && b.reg.w && a.reg.kind === b.reg.kind) };
  }

  /** One row: both places in one year. Null when neither has a value; { off } when the page's year is not one of the dataset's. */
  function row(X, v, A, B, o) {
    const raw = X.values(v.key, o.year == null ? {} : { year: o.year }); if (!raw) return null;
    if (o.year != null && raw.year !== o.year) return { off: true, v };
    const y = raw.year, L0 = { key: v.key, norm: 'value' }, norm = Core.normalize.defaultNorm(v, 'fill'), L = { key: v.key, norm }, same = norm === 'value';
    const alone = (p, yy) => { const a = X.calc(L0, yy), e = X.moe(L0, yy); return a && a[p.one] != null && isFinite(a[p.one]) ? { value: a[p.one], moe: e && e[p.one] != null ? e[p.one] : null, how: 'one' } : null; };
    const own = (p, yy) => (p.one != null ? alone(p, yy) : o.agg(X, v, p.M, yy, o.popOf(yy), p.wt));
    const fair = (p, yy) => { if (p.one != null) { const a = X.calc(L, yy), x = a ? a[p.one] : null; return x != null && isFinite(x) ? x : null; } const r = same ? own(p, yy) : Core.mapby.value(X, L, yy, p.M, p.w, { agg: o.agg, field: o.field }); if (!r) return null; const x = same ? r.value : r.v; return isFinite(x) ? x : null; };
    const r = [A, B].map(p => own(p, y)); if (!r[0] && !r[1]) return null;
    const c = [A, B].map(p => fair(p, y)), d = c[0] == null || c[1] == null ? null : c[0] - c[1];
    const m = same && d != null && r[0].moe != null && r[1].moe != null && !o.shared.ids.length ? Math.hypot(r[0].moe, r[1].moe) : null;
    const pr = X.values(v.key, { norm, year: y });
    const trend = v.static ? null : [A, B].map(p => v.ys.slice(-15).map(yy => { const x = fair(p, yy); return x == null ? null : [yy, x]; }).filter(Boolean));
    return { v, L, L0, y, same, chip: X.chip(L0, { y, exact: true }), r, c, d, m, prv: raw.values[X.geo.pr], prc: pr ? pr.values[X.geo.pr] : null, trend };
  }

  /** A difference as text: with its sign, and in percentage points (pp) between two percentages. */
  function diffText(X, L, d) {
    const pct = (X.out(L).unit || '') === '%', f = (x) => (pct ? T('{n} pp', { n: fmt(x, 1) }) : X.fmt(L, x)), t = f(Math.abs(d));
    return (t === f(0) ? '' : d > 0 ? '+' : '−') + t;
  }

  /** The two trends on one scale: the first place a solid line, the second a dashed one. */
  function lines(X, L, trend, names) {
    const t = (trend || []).map(s => (s.length > 1 ? s : [])), all = t.flat(); if (!all.length) return '';
    const xs = all.map(p => p[0]), ys = all.map(p => p[1]), x0 = Math.min(...xs), x1 = Math.max(...xs), y0 = Math.min(...ys), y1 = Math.max(...ys), w = 110, h = 32;
    const px = (x) => 3 + (x - x0) / ((x1 - x0) || 1) * (w - 6), py = (y) => h - 3 - (y - y0) / ((y1 - y0) || 1) * (h - 6);
    const lab = t.map((s, k) => (s.length ? names[k] + ': ' + T('Trend from {from} ({a}) to {to} ({b})', { from: s[0][0], a: X.fmt(L, s[0][1]), to: s[s.length - 1][0], b: X.fmt(L, s[s.length - 1][1]) }) : '')).filter(Boolean).join('. ');
    return `<svg class="pf-spark" viewBox="0 0 ${w} ${h}" role="img" aria-label="${esc(lab)}"><title>${esc(lab)}</title>${t.map((s, k) => (s.length ? `<polyline fill="none" stroke="${COLOR[k]}" stroke-width="1.6"${k ? ' stroke-dasharray="4 2"' : ''} points="${s.map(p => `${px(p[0]).toFixed(1)},${py(p[1]).toFixed(1)}`).join(' ')}"/><circle cx="${px(s[s.length - 1][0]).toFixed(1)}" cy="${py(s[s.length - 1][1]).toFixed(1)}" r="2.4" fill="${COLOR[k]}"/>` : '')).join('')}</svg>`;
  }

  const HOW = () => ({ ...ProfRegion.HOW(), one: T('The municipality\'s own figure') });
  /** The cells of a row, as HTML: about (its period and measure), val (the two places), dif, pr. The table and the brief (profile_brief.js) write a figure the same way. */
  function cells(X, r) {
    const how = HOW(), num = (x) => esc(X.fmt(r.L0, x)).replace(/,/g, ',<wbr>');   // a long total breaks after a comma on a phone, never inside a group of digits
    const under = (x) => (r.same || x == null ? '' : `<small>${esc(X.fmt(r.L, x))}</small>`);   // the same figure, as a shaded map compares it
    const val = r.r.map((x, k) => (x ? `${x.how === 'one' ? '' : `<span class="rg-mark" title="${esc(how[x.how])}">${ProfRegion.MARK[x.how]}</span> `}${num(x.value)}${x.moe != null ? ` <small class="moe">± ${esc(X.fmt(r.L0, x.moe))}</small>` : ''}${under(r.c[k])}` : '—'));
    return { about: esc(r.chip) + (r.same ? '' : ' · ' + esc(T('compared as: {measure}', { measure: X.normLabel(r.L) }))), val,
      dif: r.d == null ? '—' : `${esc(diffText(X, r.L, r.d))}${r.m != null ? ` <small class="moe">± ${esc(diffText(X, r.L, r.m).replace('+', ''))}</small>` : ''}`, pr: r.prv == null ? '—' : num(r.prv) + under(r.prc) };
  }
  /** Where the two places differ most: up to `n` rows, the largest difference first. Datasets have different units, so a difference is measured in spreads: divided by the
      standard deviation of the 78 municipios' own values of the same measure and year. Left out: a difference no larger than its margin of error; a count under
      FEW in both places, or in a municipio (a rate of few cases jumps); a score or a series near zero, where a difference says little (noIsland, noShare); the busiest road of each
      municipio (MAX), whose average is not a figure of the place; a dataset with fewer
      than half the municipios. One row for each topic (the residents and the housing units of one hazard are one) and two for each field, so one subject cannot
      fill the list. Each: { r, z }. */
  const FEW = 20, MAX = /_max_/;
  function top(X, rows, n = 10) {
    const all = rows.map(r => {
      if (r.d == null || MAX.test(r.v.key) || r.v.noIsland || r.v.noShare || (r.m != null && Math.abs(r.d) <= r.m) || (r.v.type === 'count' && Math[r.r[0].how === 'one' ? 'min' : 'max'](...r.r.map(x => x.value)) < FEW)) return null;
      const xs = (X.calc(r.L, r.y) || []).slice(0, X.geo.pr).filter(x => x != null && isFinite(x)); if (xs.length < X.geo.pr / 2) return null;
      const m = xs.reduce((t, x) => t + x, 0) / xs.length, sd = Math.sqrt(xs.reduce((t, x) => t + (x - m) ** 2, 0) / xs.length);
      return sd > 0 ? { r, z: Math.abs(r.d) / sd } : null;
    }).filter(x => x && x.z > 0).sort((p, q) => q.z - p.z);
    const seen = new Set(), field = new Map(), out = [];
    for (const x of all) {
      const topic = x.r.v.residents ? 'residents' : String(x.r.v.group).split(' · ')[1] || x.r.v.group, k = field.get(x.r.dom) || 0;
      if (seen.has(topic) || k > 1) continue;
      seen.add(topic); field.set(x.r.dom, k + 1); out.push(x); if (out.length === n) break;
    }
    return out;
  }
  /** That list as HTML, here and in the brief (its first rows); `id`: of its heading. */
  function topHtml(X, list, names, dname, id = 'pTopH') {
    if (!list.length) return '';
    const cell = ({ r, z }) => { const c = cells(X, r); return `<tr><th scope="row">${esc(T(r.v.label))}<small>${esc(dname(r.dom))} · ${c.about}</small></th><td class="num">${c.val[0]}</td><td class="num">${c.val[1]}</td><td class="num pf-dif">${c.dif}<small>${esc(T('{n} × spread', { n: fmt(z, 1) }))}</small></td><td class="num">${c.pr}</td></tr>`; };
    return `<h2 id="${id}">${esc(T('Where they differ most'))}</h2><div class="pf-brief-scroll" tabindex="0" role="region" aria-labelledby="${id}"><table class="pf-brief-tbl"><thead><tr><th scope="col">${esc(T('Dataset'))}</th>${[...names, T('Difference'), T('Puerto Rico')].map(c => `<th scope="col" class="num">${esc(c)}</th>`).join('')}</tr></thead><tbody>${list.map(cell).join('')}</tbody></table></div>
      <p class="note">${esc(T('The largest differences for their size: each is compared with how much the 78 municipios differ from one another in the same dataset (the spread, their standard deviation). At most two for each field and one for each topic. Differences within the margin of error and counts under {few} are left out. A large difference is not good or bad by itself, and it does not say why the places differ.', { few: FEW }))}</p>`;
  }
  /** The Brief button, beside the CSV, and the brief itself (js/profile_brief.js), loaded the first time it is asked for: the button, or brief=1 in the address. */
  let lib = null, drawn = null;
  const brief = () => lib || (lib = new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'js/profile_brief.js?v=3'; s.onload = ok; s.onerror = () => { s.remove(); lib = null; no(new Error(s.src)); }; document.head.append(s); }));
  function briefNow(open) {
    if (!drawn.ctx.P.complete) return open ? drawn.ctx.P.rest.then(() => briefNow(true), () => {}) : null;
    return brief().then(() => { ProfBrief.sync(drawn); if (open) ProfBrief.open(); }, () => { $('#pNote').textContent = T('The brief did not load. Check your connection and try again.'); });
  }
  function briefButton() {
    if (!$('#pBrief')) { $('#pCsv').insertAdjacentHTML('afterend', ` <button type="button" class="btn" id="pBrief" title="${esc(T('Key figures of the two places on a page to print, save as a PDF or send'))}">${esc(T('Brief'))}</button>`); $('#pBrief').onclick = () => briefNow(true); }
    if (new URLSearchParams(location.search).get('brief') === '1') briefNow(false);
  }

  const listOf = (names, lang) => new Intl.ListFormat(lang === 'es' ? 'es' : 'en').format(names);
  const linkOf = (reg, yq) => 'profile.html?' + (reg.kind === 'muni' ? 'area=' + reg.id : reg.kind === 'custom' ? 'ids=' + reg.ids.join(',') : (reg.w ? 'district=' : 'region=') + encodeURIComponent(reg.id)) + yq;

  function render(regA, regB, ctx) {
    const { X, prIdx, P, dname, lang } = ctx, A = place(X, regA), B = place(X, regB), both = shared(A, B), nm = (r) => r.name[lang] || r.name.en, names = [nm(regA), nm(regB)], [a, b] = names;
    const muni = (i) => P.muni[X.geo.names[i]] || {}, total = (p, f) => p.M.reduce((t, i) => t + (muni(i)[f] || 0), 0), yq = ctx.year == null ? '' : '&y=' + ctx.year;
    document.title = T('{a} and {b} compared · PR Data Observatory', { a, b });
    $('#pTitle').textContent = T('{a} and {b}', { a, b });
    $('#pLede').textContent = T('Every dataset for the two places, side by side and for the same year. The difference is {a} minus {b}.', { a, b });
    P.paths = P.paths || Core.minimap.project(P.fc, X.geo.names.slice(0, prIdx), 600);
    const fills = X.geo.names.slice(0, prIdx).map((_, i) => (A.one === i ? COLOR[0] : A.has(i) && B.has(i) ? BOTH : A.has(i) ? COLOR[0] : B.has(i) ? COLOR[1] : '#E6E6E6')), key = (c, t) => `<span><i style="background:${c}"></i>${esc(t)}</span>`;
    $('#pMapFig').innerHTML = Core.minimap.svg(P.paths, fills, { id: 'vs', label: T('Map of Puerto Rico with the municipios of {a} and of {b} marked', { a, b }), strong: new Set([...A.M, ...B.M]), hatch: new Set(A.one == null ? both.ids : []), titles: X.geo.names.slice(0, prIdx) })
      + `<div class="mm-legend">${key(COLOR[0], a)}${key(COLOR[1], b)}${both.ids.length && A.one == null ? key(BOTH, both.twice ? T('In both places') : T('Split between the two')) : ''}${key('#E6E6E6', T('Rest of Puerto Rico'))}</div>`;
    const places = [A, B].map((p, k) => ({ color: COLOR[k], reg: p.reg, list: p.one != null ? '' : listOf(p.M.map(i => X.geo.names[i]).sort((x, y) => x.localeCompare(y, 'es')), lang), size: p.reg.w
      ? T('{n} municipios, whole or in part · {pop} residents (Census 2020)', { n: p.M.length, pop: fmt(p.reg.pop) })
      : T(p.one != null ? '{pop} residents (Census 2020) · {area} km² of land' : '{n} municipios · {pop} residents (Census 2020) · {area} km² of land', { n: p.M.length, pop: fmt(total(p, 'population_2020')), area: fmt(total(p, 'land_km2')) }) }));
    $('#pPeers').innerHTML = places.map((p, k) => `<section class="pf-place"><h2><i style="background:${p.color}"></i>${esc(names[k])}</h2><p>${esc(p.size)}</p>
      ${p.list ? `<details><summary>${esc(T('Its municipios'))}</summary><p>${esc(p.list)}</p></details>` : ''}<p><a href="${esc(linkOf(p.reg, yq))}">${esc(T('Open its own profile'))}</a></p></section>`).join('');

    const pops = {}, field = (i, f) => { const x = muni(i)[f]; return x == null ? null : x; };
    const popOf = (y) => pops[y] || (pops[y] = { pop: X.V.population ? X.calc({ key: 'population', norm: 'value' }, X.resolve('population', y).y) : null, field });
    const made = X.list().map(v => row(X, v, A, B, { agg: ProfRegion.agg, popOf, field, year: ctx.year, shared: both })).filter(Boolean), rows = made.filter(r => !r.off);
    P.rows = rows; P.off = made.length - rows.length; ctx.yearMenu();
    const byDom = new Map(); rows.forEach(r => { r.dom = P.parent.get(P.domainOf.get(X.dictId(r.v.key))) || 'other'; if (!byDom.has(r.dom)) byDom.set(r.dom, []); byDom.get(r.dom).push(r); });
    const all = [...P.domains.map(d => d.id).filter(id => byDom.has(id)), ...[...byDom.keys()].filter(k => !P.domains.some(d => d.id === k))], order = P.complete ? all : all.slice(0, 1);
    const cols = [[a, 1], [b, 1], [T('Difference'), 1], [T('Puerto Rico'), 1], [T('Trend')]];
    const cell = (r) => { const c = cells(X, r); return `<tr><th scope="row">${esc(T(r.v.label))}<small>${c.about}</small></th><td class="num">${c.val[0]}</td><td class="num">${c.val[1]}</td><td class="num pf-dif">${c.dif}</td><td class="num">${c.pr}</td><td>${lines(X, r.L, r.trend, names)}</td></tr>`; };
    $('#pSections').innerHTML = order.map(id => {
      const rs = byDom.get(id), groups = new Map(); rs.forEach(r => { const g = r.v.group; if (!groups.has(g)) groups.set(g, []); groups.get(g).push(r); });
      return `<section class="d-block pf-sec" id="dom-${esc(id)}" aria-labelledby="h-${esc(id)}"><h2 id="h-${esc(id)}">${esc(dname(id))} <small>${esc(Tn(rs.length, '{n} dataset', '{n} datasets'))}</small></h2>
        <div class="tbl-wrap" tabindex="0" role="region" aria-label="${esc(T('{field}: datasets for {name}, scrollable', { field: dname(id), name: listOf(names, lang) }))}"><table class="pt pf-tbl pf-vs">${ctx.head(cols)}
        ${[...groups].map(([g, gr]) => `<tbody>${ctx.groupRow(g, cols)}${gr.map(cell).join('')}</tbody>`).join('')}</table></div></section>`;
    }).join('') + (P.complete ? '' : `<p class="note pf-wait" role="status">${esc(T('Loading the other fields…'))}</p>`);
    if (!$('#pTop')) $('#pFindBar').insertAdjacentHTML('beforebegin', '<section class="d-block pf-top" id="pTop" data-t="skip"></section>');
    $('#pTop').innerHTML = P.complete ? topHtml(X, top(X, rows), names, dname) : ''; $('#pTop').hidden = !$('#pTop').innerHTML;   // with every dataset: the first field alone would give another list
    $('#profNav').innerHTML = `<h2 class="side-h">${esc(T('On this page'))}</h2>` + order.map(id => `<a href="#dom-${esc(id)}">${esc(dname(id))} <small>${byDom.get(id).length}</small></a>`).join('');
    const left = X.list().length - made.length, shareNames = listOf(both.ids.map(i => X.geo.names[i]), lang);
    const bothNote = !both.ids.length ? '' : A.one != null ? T('{a} is also counted in {b}, so the two are more alike than {a} and the rest of {b} would be.', { a, b }) : both.twice ? T('In both places: {names}. Their figures count in both, so the two places are more alike than they would be apart.', { names: shareNames }) : T('Split between the two districts: {names}. Each district takes its share of the residents.', { names: shareNames });
    $('#pNote').textContent = [P.notice || '', ctx.yearNote(),
      bothNote,
      T('Σ is a count or total, added up; ⊕ a share whose parts are published, pooled; ≈ an average of the municipios weighted by residents, or by land area for a share of land (an estimate). An asterisk marks an estimate with a municipio split between districts.'),
      T('For a count or a total, the smaller figure under it is the one to compare: it takes the size of the place into account. The difference and the trend use that figure, before it is rounded. In the trend, {a} is the solid line and {b} the dashed one.', { a, b }),
      T('A difference is shown with a margin of error (±) when both figures have one: if the margin is larger than the difference, the two places may not differ. The other differences have no margin and small ones should be read with care. A larger number is not always better.'),
      P.complete && left ? Tn(left, '{n} dataset has no value for either place and is left out.', '{n} datasets have no value for either place and are left out.') : '',
      P.complete && P.failed.length ? T('Some data did not load, so some datasets are missing. Reload the page to try again.') : ''].filter(Boolean).join(' ');
    drawn = { names, made, ctx, bothNote, places }; briefButton();
  }

  function csv(regA, regB, ctx) {
    const { X, P, dname, lang } = ctx, [a, b] = [regA, regB].map(r => r.name[lang] || r.name.en), how = HOW(), moe = (n) => T('{name}: margin of error', { name: n }), cmp = (n) => T('{name}: compared value', { name: n });
    const head = [T('Field'), T('Group'), T('Dataset'), T('Year'), a, moe(a), T('{name}: method', { name: a }), b, moe(b), T('{name}: method', { name: b }), T('Puerto Rico'), T('Compared as'), cmp(a), cmp(b), T('Difference ({a} minus {b})', { a, b }), T('Margin of error of the difference'), cmp(T('Puerto Rico'))];
    const of = (x) => (x ? [x.value, x.moe, how[x.how]] : [null, null, null]);
    const rows = P.rows.map(r => [dname(r.dom), T(r.v.group), T(r.v.label), r.chip, ...of(r.r[0]), ...of(r.r[1]), r.prv, X.normLabel(r.L), r.c[0], r.c[1], r.d, r.m, r.prc]);
    saveFile({ name: `pr_comparison_${regA.id}_${regB.id}${ctx.year == null ? '' : '_' + ctx.year}.csv`, rows: [head, ...rows], from: X.from(P.rows.map(r => r.v.key)), blank: X.blanks(P.rows.map(r => r.v.key)) });
  }

  if (typeof module === 'object' && module.exports) module.exports = { place, shared, row, diffText, top, FEW };
  return { place, shared, row, cells, top, topHtml, render, csv };
})();
