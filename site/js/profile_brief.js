/* PR Data Observatory: the brief of two regions or districts (profile.html?region=ersv&vs=reg-capital&brief=1; docs/regions.md). Loaded by profile_compare.js on first use: the
   Brief button, or an address with brief=1. A page of one or two sheets to print, save as a PDF or send: the two places on the map, a fixed list of key figures (KEYS), the MOST datasets where they differ most,
   what is missing, how to read them, and the source and license of each.
   It adds no figure: every number is a cell of the comparison (ProfCompare.cells), for the same year and with the same margins. The list is the same for every pair of
   places, so it is never chosen for what it shows, and the brief says where the rest is. What sets this pair apart comes after it, under its own
   heading and with its rule: the first rows of the comparison's own list (ProfCompare.top). */
const ProfBrief = (() => {
  'use strict';
  // Two or so of each field, among the datasets that most pairs of places have (tests/profile_brief.test.js checks that each one exists)
  const KEYS = ['population', 'pop_change_since_2020_pct', 'age65_pct', 'median_hh_income', 'poverty_pct', 'laus_unemp_rate', 'qcew_jobs', 'tourism_places', 'owner_occupied_pct', 'vacancy_pct',
    'median_gross_rent', 'renter_cost_burden_pct', 'bachelors_pct', 'acs_uninsured_pct', 'hc_drive_min', 'no_internet_pct', 'no_vehicle_hh_pct', 'exp_flood_sfha_pop'];

  const MOST = 5;   // rows of "Where they differ most": with more, the brief needs a third sheet

  /** The key figures among `made` (every row of the comparison, those off the page's year included), in the order of KEYS, and what is missing: { rows, gaps: [{ v, why, who }] };
      why: 'year' (no figure for the page's year), 'both' or 'one' (who: 0 or 1). A dataset the page does not hold (its file did not load) is left out. */
  function pick(X, made) {
    const by = new Map(made.map(r => [r.v.key, r])), rows = [], gaps = [];
    for (const k of KEYS) {
      const v = X.V[k], r = by.get(k); if (!v) continue;
      if (!r) gaps.push({ v, why: 'both' });
      else if (r.off) gaps.push({ v, why: 'year' });
      else { rows.push(r); r.r.forEach((x, who) => { if (!x) gaps.push({ v, why: 'one', who }); }); }
    }
    return { rows, gaps };
  }
  /** Whether a difference is no larger than its margin of error: the two places may not differ. */
  const unclear = (r) => r.m != null && r.d != null && Math.abs(r.d) <= r.m;

  let credits = null, C = null, pushed = false, last = null;   // C: data/credits.json once it has arrived; last: what the comparison drew
  const asked = () => new URLSearchParams(location.search).get('brief') === '1';
  const address = (on, lang) => { const u = new URL(location.href); if (on) u.searchParams.set('brief', '1'); else u.searchParams.delete('brief'); if (lang) u.searchParams.set('lang', lang); u.hash = ''; return u; };
  const box = () => $('#pBriefDoc') || (document.body.insertAdjacentHTML('beforeend', '<article class="pf-brief" id="pBriefDoc" data-t="skip" aria-labelledby="pBriefH" hidden></article>'), $('#pBriefDoc'));
  /** The sources and licenses, through the code the downloads use (js/download.js). */
  function loadCredits() {
    const script = () => (typeof Download !== 'undefined' ? Promise.resolve() : new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'js/download.js?v=2'; s.onload = ok; s.onerror = no; document.head.append(s); }));
    return credits || (credits = Promise.all([script(), fetchJson('data/credits.json')]).then(([, got]) => got).catch(() => { credits = null; return null; }));
  }
  /** Each source once, with the figures that come from it; sources of the same figures share a line (an overlay of roads and landslides has a dozen). */
  function sources(rows) {
    if (!C) return `<li>${esc(T('Loading…'))}</li>`;
    const by = new Map();
    rows.forEach(r => { const ss = Download.sources(C, last.ctx.X.from(r.v.key)); (ss.length ? ss : [{ id: '', n: T('See the data dictionary'), l: '' }]).forEach(s => { if (!by.has(s.id)) by.set(s.id, { s, of: [] }); by.get(s.id).of.push(T(r.v.label)); }); });
    const lines = new Map(); by.forEach(({ s, of }) => { const t = of.join('; '); if (!lines.has(t)) lines.set(t, []); lines.get(t).push(`<b>${esc(s.n)}</b>${s.l ? ` (${esc(s.l)})` : ''}`); });
    return [...lines].map(([t, ss]) => `<li>${ss.join('; ')}: ${esc(t)}</li>`).join('');
  }

  function draw() {
    const { names, made, ctx, both, shareNames } = last, { X, P } = ctx, [a, b] = names, { rows, gaps } = pick(X, made), most = ProfCompare.top(X, P.rows, MOST), used = [...new Set([...rows, ...most.map(t => t.r)])], other = I18N.lang === 'es' ? 'en' : 'es';
    const day = new Date().toLocaleDateString(I18N.lang === 'es' ? 'es-PR' : 'en-US', { year: 'numeric', month: 'long', day: 'numeric' }), ic = (n) => `<span class="ms-icon" aria-hidden="true">${n}</span>`;
    const tr = (r) => { const c = ProfCompare.cells(X, r); return `<tr><th scope="row">${esc(T(r.v.label))}<small>${c.about}</small></th><td class="num">${c.val[0]}</td><td class="num">${c.val[1]}</td><td class="num">${c.dif}${unclear(r) ? `<small>${esc(T('within the margin of error'))}</small>` : ''}</td><td class="num">${c.pr}</td></tr>`; };
    const why = (g) => (g.why === 'year' ? T('its source has no figure for {year}', { year: ctx.year }) : g.why === 'both' ? T('no value for one or more municipios of each place') : T('no value for one or more municipios of {name}', { name: names[g.who] }));
    const marks = new Set(used.flatMap(r => r.r.filter(Boolean).map(x => ProfRegion.MARK[x.how])));
    const read = [
      ctx.year == null ? T('Each figure is of the latest period its source has, the same for the two places. The rows can be of different years.') : T('Every figure is of {year}.', { year: ctx.year }),
      T('For a count or a total, the smaller figure under it is the one to compare: it takes the size of the place into account. The difference is {a} minus {b} in that figure, before it is rounded.', { a, b }),
      T('Σ is a count or total, added up; ⊕ a share whose parts are published, pooled; ≈ an average of the municipios weighted by residents, or by land area for a share of land (an estimate). An asterisk marks an estimate with a municipio split between districts.'),
      T('A difference has a margin of error (±) only when both figures have one. The others have none, and small ones should be read with care. A larger number is not always better.'),
      both.ids.length ? (both.twice ? T('In both places: {names}. Their figures count in both, so the two places are more alike than they would be apart.', { names: shareNames }) : T('Split between the two districts: {names}. Each district takes its share of the residents.', { names: shareNames })) : '',
      P.failed.length ? T('Some data did not load, so some datasets are missing. Reload the page to try again.') : ''].filter(Boolean);
    const page = address(false), here = address(true).href;
    box().innerHTML = `<div class="pf-brief-actions"><button type="button" class="btn" data-do="close">${esc(T('Back to the comparison'))}</button> <button type="button" class="btn primary" data-do="print">${esc(T('Print or save as PDF'))}</button> <button type="button" class="btn" data-do="link">${esc(T('Copy link'))}</button>
        <a class="btn" href="${esc(address(true, other).href)}" lang="${other}" hreflang="${other}">${other === 'es' ? 'Ver en español' : 'See in English'}</a> <span role="status" id="pBriefSaid"></span></div>
      <header><p class="kicker">${esc(T('PR Data Observatory · Foundation for Puerto Rico'))}</p><h1 id="pBriefH" tabindex="-1">${esc(T('{a} and {b}', { a, b }))}</h1>
        <p class="note">${esc(ctx.year == null ? T('Key figures side by side, latest available') : T('Key figures side by side, {year}', { year: ctx.year }))} · ${esc(T('Prepared on {date}', { date: day }))} · ${esc($('#snapshotLabel').textContent)}</p></header>
      <div class="prof-top"><div class="prof-map">${$('#pMapFig').innerHTML.replace(/mmh-vs/g, 'mmh-br')}</div><div>${last.places.map((p, k) => `<section class="pf-place"><h2><i style="background:${p.color}"></i>${esc(names[k])}</h2><p>${esc(p.size)}</p><p>${esc(p.list)}</p></section>`).join('')}</div></div>
      <h2>${esc(T('Key figures'))}</h2>
      ${rows.length ? `<div class="pf-brief-scroll" tabindex="0" role="region" aria-label="${esc(T('Key figures'))}"><table class="pf-brief-tbl"><thead><tr><th scope="col">${esc(T('Dataset'))}</th>${[a, b, T('Difference'), T('Puerto Rico')].map(c => `<th scope="col" class="num">${esc(c)}</th>`).join('')}</tr></thead><tbody>${rows.map(tr).join('')}</tbody></table></div>` : `<p>${esc(T('None of the key figures has a value here. Choose another period on the comparison.'))}</p>`}
      <p class="note">${esc(T('The key figures are the same for every pair of places. The comparison has {n} datasets:', { n: fmt(P.rows.length) }))} <a href="${esc(page.href)}">${esc(page.href)}</a></p>
      <section class="pf-top">${ProfCompare.topHtml(X, most, names, ctx.dname, 'pBriefTopH')}</section>
      ${gaps.length ? `<h2>${esc(T('What is missing'))}</h2><ul>${gaps.map(g => `<li><b>${esc(T(g.v.label))}</b>: ${esc(why(g))}.</li>`).join('')}</ul>` : ''}
      <h2>${esc(T('How to read these figures'))}</h2><ul>${read.filter(t => !/^Σ/.test(t) || marks.size).map(t => `<li>${esc(t)}</li>`).join('')}</ul>
      <h2>${esc(T('Sources and licenses'))}</h2><ul id="pBriefSrc">${sources(used)}</ul>`;
    const said = (t) => { $('#pBriefSaid').textContent = t; };
    box().querySelectorAll('[data-do]').forEach(btn => { btn.onclick = () => {
      if (btn.dataset.do === 'close') close();
      else if (btn.dataset.do === 'print') window.print();
      else (navigator.clipboard ? navigator.clipboard.writeText(here) : Promise.reject()).then(() => said(T('Link copied. It opens this brief.')), () => said(T('This browser did not allow the copy: copy the address of the page.')));
    }; });
    if (!C) loadCredits().then(got => { if (!got) return; C = got; const ul = $('#pBriefSrc'); if (ul) ul.innerHTML = sources(used); });
  }

  /** The brief follows the address: on with brief=1 while two places are compared and every dataset has loaded. o: what the comparison drew (profile_compare.js). */
  function sync(o) {
    if (o) last = o;
    const on = asked() && !!last && last.ctx.P.complete, was = document.body.classList.contains('pf-briefing');
    document.body.classList.toggle('pf-briefing', on); box().hidden = !on;
    if (on) draw(); else box().innerHTML = '';
    if (on && !was) { window.scrollTo(0, 0); $('#pBriefH').focus({ preventScroll: true }); } else if (was && !on) $('#pBrief').focus();
  }
  function open() { if (!asked()) { history.pushState(null, '', address(true)); pushed = true; } sync(); }
  function close() {
    if (pushed) { pushed = false; history.back(); return; }   // Back undoes the opening; popstate puts the brief away
    history.replaceState(null, '', address(false)); sync();
  }
  if (typeof window !== 'undefined' && window.addEventListener) window.addEventListener('popstate', () => { if (!asked()) pushed = false; sync(); });

  if (typeof module === 'object' && module.exports) module.exports = { KEYS, MOST, pick, unclear };
  return { KEYS, pick, sync, open, close };
})();
