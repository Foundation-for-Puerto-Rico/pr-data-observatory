/* PR Data Observatory: the comparison brief (compare.html loads it on first use: the Brief button, or a link with brief=1, which js/compare.js reads before it rewrites the address; docs/municipality-focus.md, "The brief").
   A page a person can print, save as a PDF or send as a link: the municipalities compared, the period, the table as it is on the page, the highest and the lowest
   of each row, what is missing and why, how to read the periods, and the source and license of every indicator.

   It adds no figure. Every number is a cell of the table (core/compare.js row()), written as the table writes it. "Highest" and "lowest" restate a row; they are
   not a score, and the brief says a larger number is not always the better one. A cell without a value is listed with its reason and is never a zero.

   The brief is in the page's language, with a link that opens the same brief in the other one. Its address is the comparison's with brief=1, so the link gives
   the same municipalities, indicators and year. */
const CmpBrief = (() => {
  const RE = /(^#|&)brief=1(?=&|$)/;
  let on = (typeof CMP_BRIEF !== 'undefined' && CMP_BRIEF.start) || RE.test(location.hash), credits = null, C = null, pushed = false;   // C: data/credits.json once it has arrived   // read before compare.js writes the address it understands
  const box = () => document.getElementById('cmpBriefDoc');
  const withBrief = (h) => (RE.test(h) ? h : (h && h !== '#' ? h + '&brief=1' : '#brief=1'));
  const without = (h) => { const s = h.replace(RE, (all, lead) => (lead === '#' ? '#' : '')).replace(/^#&/, '#'); return s === '#' ? '' : s; };
  const put = (h) => { if (h !== location.hash) history.replaceState(null, '', location.pathname + location.search + h); };
  const other = () => (I18N.lang === 'es' ? 'en' : 'es');
  const otherHref = () => { const u = new URL(location.href); u.searchParams.set('lang', other()); u.hash = withBrief(without(location.hash)); return u.pathname + u.search + u.hash; };
  /** The sources and licenses (data/credits.json), read once through the same code the downloads use. */
  function loadCredits() {
    if (credits) return credits;
    const script = () => (typeof Download !== 'undefined' ? Promise.resolve() : new Promise((ok, no) => { const s = document.createElement('script'); s.src = 'js/download.js?v=1'; s.onload = ok; s.onerror = no; document.head.appendChild(s); }));
    return (credits = Promise.all([script(), fetchJson('data/credits.json')]).then(([, got]) => got).catch(() => { credits = null; return null; }));
  }
  const fromOf = (r) => (r.key === CP.AREA ? ['census_tiger'] : CMP.E.from(r.key));

  const srcRows = (rows) => rows.map(r => {
      const ss = C && typeof Download !== 'undefined' ? Download.sources(C, fromOf(r)) : [];
      return `<tr><th scope="row">${esc(r.label)}</th><td>${ss.length ? ss.map(x => esc(x.n)).join('<br>') : esc(C ? T('See the data dictionary') : T('Loading…'))}</td><td>${ss.length ? ss.map(x => esc(x.l)).join('<br>') : ''}</td></tr>`;
    }).join('');
  function draw() {
    const s = CMP.s, pos = s.m.map((_, k) => k), names = s.m.map(nameOf), rows = rowsNow(pos).filter(r => !r.pending), B = CP.brief(rows, names);
    const day = new Date().toLocaleDateString(I18N.lang === 'es' ? 'es-PR' : 'en-US', { year: 'numeric', month: 'long', day: 'numeric' });
    const list = (a) => (a.length < 2 ? a.join('') : a.slice(0, -1).join(', ') + ' ' + T('and') + ' ' + a[a.length - 1]);
    const unit = (r) => [r.unit === '%' ? T('percent') : r.unit === '$' ? T('US dollars') : r.unit, (r.suffix || '').trim()].filter(Boolean).join(' ');
    const table = `<table class="cmp-brief-table"><thead><tr><th scope="col">${esc(T('Indicator'))}</th><th scope="col">${esc(T('Period'))}</th>${names.map(n => `<th scope="col" class="num">${esc(n)}</th>`).join('')}<th scope="col" class="num">${esc(T('Puerto Rico'))}</th></tr></thead><tbody>${rows.map(r => {
      const th = `<th scope="row">${esc(r.label)}${unit(r) ? `<small>${esc(unit(r))}</small>` : ''}</th>`;
      if (r.status === 'none') return `<tr>${th}<td>—</td><td colspan="${names.length + 1}" class="miss">${esc(r.why)}</td></tr>`;
      return `<tr>${th}<td>${esc(r.period)}</td>${r.cells.map(c => (c.status === 'value' ? `<td class="num">${esc(c.text)}</td>` : `<td class="num miss">${esc(c.text)}</td>`)).join('')}<td class="num">${r.pr ? esc(r.pr.text) : `<span class="miss">${esc(T('No island figure'))}</span>`}</td></tr>`;
    }).join('')}</tbody></table>`;
    const facts = B.facts.map(f => `<li><b>${esc(f.label)}</b> (${esc(f.period)}): ${f.same
      ? esc(T('the same in {names}: {value}.', { names: list(f.who), value: f.text }))
      : esc(T('highest in {high} ({hv}); lowest in {low} ({lv}).', { high: list(f.high.who), hv: f.high.text, low: list(f.low.who), lv: f.low.text }))}${f.partial ? ' ' + esc(T('Among the municipalities that have a value.')) : ''}</li>`).join('');
    const gaps = B.gaps.map(g => `<li><b>${esc(g.label)}</b>${g.period ? ` (${esc(g.period)})` : ''}${g.who ? ', ' + esc(g.who) : ''}: ${esc(g.why)}</li>`).join('');
    const read = [T('Every value in a row is for the period in its "Period" column. A value the source does not report is written as missing: it is never filled from another year and is not a zero.')];
    if (s.year != null) read.push(T('This brief is for {year}. An indicator its source did not publish for {year} has no values here.', { year: s.year }));
    else read.push(T('Each indicator is at its own latest period, so the rows can be of different years. Choose a year on the comparison to hold them to one.'));
    if (rows.some(r => r.timeType === 'window')) read.push(T('A period written as a span of years (for example 2020–2024) is a five-year survey estimate, not one year. It has a margin of error, which the area profile of each municipality gives.'));
    if (rows.some(r => r.fixed && r.key !== CP.AREA)) read.push(T('An indicator of one date is not a yearly series: it keeps its date whatever year is chosen.'));
    if (rows.some(r => r.norm && r.norm !== 'value')) read.push(T('A row "per 1,000 residents", "per resident" or "per km²" is worked out by the Observatory from the published count and the population or land area of the same period. The row\'s name says so.'));
    if (rows.some(r => /^(crece_|prof_)/.test(r.key))) read.push(T('CRECE (2024-25) and META-PR (2014-15 to 2018-19) are different tests. Their results are separate indicators and do not form one trend.'));
    if (CMP.failed.length) read.push(T('Some data files did not load, so their indicators are missing here: {files}.', { files: CMP.failed.join(', ') }));
    const src = srcRows(rows);
    const href = location.origin + location.pathname + location.search + withBrief(without(location.hash));
    box().innerHTML = `
      <div class="cmp-brief-actions">
        <button type="button" class="btn" data-brief="close">${ic('arrow_back')}${esc(T('Back to the comparison'))}</button>
        <button type="button" class="btn primary" data-brief="print">${ic('print')}${esc(T('Print or save as PDF'))}</button>
        <button type="button" class="btn" data-brief="csv">${ic('download')}${esc(T('Download CSV'))}</button>
        <button type="button" class="btn" data-brief="link">${ic('link')}${esc(T('Copy link'))}</button>
        <a class="btn" href="${esc(otherHref())}" lang="${other()}" hreflang="${other()}">${other() === 'es' ? 'Ver en español' : 'See in English'}</a>
        <span class="cmp-brief-said" role="status" aria-live="polite"></span>
      </div>
      <header class="cmp-brief-head">
        <p class="kicker">${esc(T('PR Data Observatory · Foundation for Puerto Rico'))}</p>
        <h1 id="cmpBriefH" tabindex="-1">${esc(T('Comparison brief: {names}', { names: list(names) }))}</h1>
        <p class="meta">${esc(s.year != null ? T('Period: {year}', { year: s.year }) : T('Period: the latest each indicator has'))} · ${esc(T('Prepared on {date}', { date: day }))} · ${esc(document.getElementById('snapshotLabel').textContent)}</p>
      </header>
      ${names.length && rows.length ? `
      <h2>${esc(T('The figures'))}</h2>
      <div class="cmp-brief-scroll" tabindex="0" role="region" aria-label="${esc(T('The figures'))}">${table}</div>
      ${names.length > 1 ? `<h2>${esc(T('What the table shows'))}</h2>
      <p class="note">${esc(T('These sentences restate the table and add nothing to it. Highest and lowest are not better and worse: for some indicators the lower number is the better one.'))}</p>
      ${facts ? `<ul>${facts}</ul>` : `<p>${esc(T('No row has a value in two or more of these municipalities.'))}</p>`}` : ''}
      <h2>${esc(T('What is missing'))}</h2>
      ${gaps ? `<p class="note">${esc(T('A missing value is not a zero. The reason is the one the source or the Observatory gives.'))}</p><ul>${gaps}</ul>` : `<p>${esc(T('Every cell of the table has a value.'))}</p>`}
      <h2>${esc(T('How to read these figures'))}</h2>
      <ul>${read.map(x => `<li>${esc(x)}</li>`).join('')}</ul>
      <h2>${esc(T('Sources and licenses'))}</h2>
      <div class="cmp-brief-scroll" tabindex="0" role="region" aria-label="${esc(T('Sources and licenses'))}"><table class="cmp-brief-table"><thead><tr><th scope="col">${esc(T('Indicator'))}</th><th scope="col">${esc(T('Source'))}</th><th scope="col">${esc(T('License or terms'))}</th></tr></thead><tbody id="cmpBriefSrc">${src}</tbody></table></div>
      <p class="note">${esc(T('The definition of each indicator, its method and its cautions are in the data dictionary. The CSV carries the same sources and licenses.'))}</p>` : `<p>${esc(T('Choose municipalities and indicators on the comparison first: this brief has nothing to show yet.'))}</p>`}
      <p class="cmp-brief-link">${esc(T('This brief:'))} <span data-brief-url>${esc(href)}</span></p>`;
    const said = (m) => { box().querySelector('.cmp-brief-said').textContent = m; };
    box().querySelectorAll('[data-brief]').forEach(b => { b.onclick = () => {
      const k = b.dataset.brief;
      if (k === 'close') close();
      else if (k === 'print') window.print();
      else if (k === 'csv') document.getElementById('cmpCsv').click();
      else if (k === 'link') (navigator.clipboard ? navigator.clipboard.writeText(href) : Promise.reject()).then(() => said(T('Link copied. It opens this brief.')), () => said(T('Copy the address at the end of the brief: this browser did not allow the copy.')));
    }; });
  }

  /** Called at the end of every drawing of the page (compare.js render()): the brief shows what the page holds now, or is put away. */
  function sync() {
    const b = box(); if (!b || typeof CMP === 'undefined' || !CMP.s) return;
    document.body.classList.toggle('cmp-briefing', on); b.hidden = !on;
    if (!on) { b.innerHTML = ''; return; }
    put(withBrief(location.hash));   // compare.js writes the address it knows: the brief's key is put back after it
    draw();
    if (!C) loadCredits().then(got => {   // the sources arrive after the first drawing: only their table is filled, so the keyboard stays where it is
      if (!got) return; C = got; const tb = document.getElementById('cmpBriefSrc');
      if (on && tb) tb.innerHTML = srcRows(rowsNow(CMP.s.m.map((_, k) => k)).filter(r => !r.pending));
    });
  }
  function open() {
    if (on) return;
    on = true; pushed = true; history.pushState(null, '', location.pathname + location.search + withBrief(location.hash)); sync();
    const h = document.getElementById('cmpBriefH'); if (h) h.focus(); window.scrollTo(0, 0);
  }
  function close() {
    if (!on) return;
    if (pushed) { pushed = false; history.back(); return; }   // Back undoes the opening; popstate puts the brief away
    on = false; put(without(location.hash)); sync();
    const b = document.getElementById('cmpBrief'); if (b) b.focus();
  }
  /** Back and Forward: the brief follows the address. compare.js calls this before it draws the page again (its listener runs before this file's, and its drawing would put brief=1 back). */
  function nav() { const now = RE.test(location.hash); if (now === on) return; on = now; if (!on) pushed = false; sync(); if (!on) { const b = document.getElementById('cmpBrief'); if (b) b.focus(); } }
  window.addEventListener('popstate', nav);
  { const b = document.getElementById('cmpBrief'); if (b) b.onclick = open; }
  return { sync, open, close, nav, isOpen: () => on };
})();
