/* The "Data checks" section of the Data management page (decision 122, step 1; docs/data-management.md, "Data checks").
   datamgmt.js loads it after the page is ready, with its Spanish module 'checks'. It reads data/data_checks.json (node tests/data_checks.js): the consistency
   rules that run on every proposed change, and every flag a person reviewed, with its reason, what was checked and its status. */
const DataChecks = (() => {
  'use strict';
  /** Years as runs ("1997–2025, 2028") and changes between two years ("2018 → 2019"), in that order. */
  function periodsText(periods) {
    const years = [], pairs = [];
    for (const p of periods || []) (/^\d{4}$/.test(p) ? years : pairs).push(p);
    const runs = [];
    for (const y of years.map(Number).sort((a, b) => a - b)) { const r = runs[runs.length - 1]; if (r && y === r[1] + 1) r[1] = y; else runs.push([y, y]); }
    return [...runs.map(([a, b]) => a === b ? String(a) : `${a}–${b}`), ...pairs.map(p => p.replace('-', ' → '))].join(', ');
  }
  /** A published value as the facts and spot check tables show it: dollars with a sign, percentages, knots and kilometers with their unit. */
  function valueText(v, unit, f) {
    if (v == null) return '—';
    const d = Number.isInteger(v) ? 0 : Math.min(2, (String(v).split('.')[1] || '').length);
    if (unit === '$' || unit === 'USD') return '$' + f(v, d);
    return f(v, d) + (unit === '%' ? '%' : unit === 'kt' || unit === 'km' ? ' ' + unit : '');
  }
  /** A rule's result: passed, or how many flagged datasets are explained, to fix and not yet reviewed. */
  function result(rule) {
    return rule.datasets ? { passed: false, explained: rule.explained || 0, to_fix: rule.to_fix || 0, new: rule.new || 0 } : { passed: true };
  }
  return { periodsText, result, valueText };
})();

if (typeof module !== 'undefined' && module.exports) module.exports = DataChecks;
else DataChecks.start = function () {
  const LANG = I18N.lang, pick = (o) => o ? (o[LANG] || o.en) : '';
  const STATUS = { explained: ['check_circle', 'cleared', T('Explained')], to_fix: ['pending', 'open', T('To fix')], new: ['help', 'unstated', T('Not yet reviewed')] };   // the colors of the review column
  const chip = (s) => { const [icon, cls, label] = STATUS[s] || STATUS.new; return `<span class="dm-st ${cls}"><span class="ms-icon" aria-hidden="true">${icon}</span>${esc(label)}</span>`; };
  const fail = (e) => { $('#dcRules').innerHTML = `<tbody><tr><td>${esc(T('The data checks could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</td></tr></tbody>`; };
  function resultCell(r) {
    const x = DataChecks.result(r);
    if (x.passed) return `<span class="dm-st cleared"><span class="ms-icon" aria-hidden="true">check_circle</span>${esc(T('Passed'))}</span>`;
    const parts = [x.explained ? Tn(x.explained, '{n} explained', '{n} explained') : '', x.to_fix ? Tn(x.to_fix, '{n} to fix', '{n} to fix') : '', x.new ? Tn(x.new, '{n} not yet reviewed', '{n} not yet reviewed') : ''].filter(Boolean);
    return esc(Tn(r.datasets, '{n} dataset flagged', '{n} datasets flagged')) + `<br><small>${esc(parts.join(' · '))}</small>`;
  }
  function render(dc) {
    const rules = dc.rules || [], flags = dc.flags || [], name = {};
    rules.forEach(r => { name[r.id] = pick(r.name); });
    const toFix = flags.filter(f => f.status === 'to_fix').length, fresh = flags.filter(f => f.status === 'new').length;
    $('#dcLede').textContent = T('{n} rules run over the {series} series the map loads, for the 78 municipios and Puerto Rico in every year, on every proposed change to the observatory, before it is published. A flag is a figure that breaks a rule, which can be right: a person compares it with its source once and records the reason. A new flag stops the change until it is fixed or explained.', { n: fmt(rules.length), series: fmt(dc.series) });
    const fx = dc.facts || { facts: 0, agree: 0, list: [] };
    $('#dcStatus').innerHTML = esc(T('Results last changed on {date}: {n} of {m} rules passed; {f} datasets flagged.', { date: dc.changed, n: fmt(rules.filter(r => !r.datasets).length), m: fmt(rules.length), f: fmt(flags.length) }))
      + (fx.facts ? ' ' + esc(T('{a} of {n} facts from the source agree.', { a: fmt(fx.agree), n: fmt(fx.facts) })) : '')
      + (toFix ? ' ' + esc(Tn(toFix, '{n} of them differs from its source and is to be fixed.', '{n} of them differ from their sources and are to be fixed.')) : '')
      + (fresh ? ' ' + esc(Tn(fresh, '{n} is not yet reviewed.', '{n} are not yet reviewed.')) : '');
    $('#dcRules').innerHTML = `<caption class="sr-only">${esc(T('The rules of the data checks and their results'))}</caption><thead><tr><th scope="col">${esc(T('Check'))}</th><th scope="col">${esc(T('What it tests'))}</th><th scope="col">${esc(T('Result'))}</th></tr></thead>`
      + `<tbody>${rules.map(r => `<tr><th scope="row">${esc(pick(r.name))}</th><td>${esc(pick(r.what))}</td><td class="dc-res">${resultCell(r)}</td></tr>`).join('')}</tbody>`;
    const ds = (f) => `<a href="${f.doc ? `dictionary.html#${encodeURIComponent(f.doc)}` : `dictionary.html?q=${encodeURIComponent(f.key)}#browse`}">${esc(pick(f.label))}</a>`;
    $('#dcFactsLede').textContent = T('{n} figures, each compared with what its publisher states on its own page, table or file, on every proposed change and before the site is published. A fact that disagrees stops both until a person decides whether the file or the fact is wrong. Topic by topic, every series the map loads gets two facts or more, or the reason no publisher states it.', { n: fmt(fx.facts) });
    const okChip = (ok) => ok ? `<span class="dm-st cleared"><span class="ms-icon" aria-hidden="true">check_circle</span>${esc(T('Agrees'))}</span>` : `<span class="dm-st open"><span class="ms-icon" aria-hidden="true">error</span>${esc(T('Differs'))}</span>`;
    const src = (s) => `<a href="${esc(s.url)}" rel="noopener">${esc(s.name)}</a>${s.where ? `<br><small>${esc(pick(s.where))}</small>` : ''}`;
    const topics = fx.topics || [];
    $('#dcTopics').innerHTML = `<caption class="sr-only">${esc(T('Facts by topic'))}</caption><thead><tr><th scope="col">${esc(T('Topic'))}</th><th scope="col">${esc(T('Series the map loads'))}</th><th scope="col">${esc(T('With two facts or more'))}</th><th scope="col">${esc(T('No published figure'))}</th><th scope="col">${esc(T('Status'))}</th></tr></thead>`
      + `<tbody>${topics.map(t => `<tr><th scope="row">${esc(pick(t.name))}</th><td class="dc-res">${fmt(t.series)}</td><td class="dc-res">${fmt(t.facts)}</td><td class="dc-res">${fmt(t.no_figure)}</td><td>${t.done ? `<span class="dm-st cleared"><span class="ms-icon" aria-hidden="true">check_circle</span>${esc(T('Every series, {date}', { date: t.done }))}</span>` : esc(T('In progress'))}</td></tr>`).join('')}</tbody>`;
    $('#dcNoFig').innerHTML = (fx.no_figure || []).map(x => `<p class="dc-nofig"><strong>${esc(T('No published figure:'))}</strong> ${esc(x.label ? pick(x.label) : x.labels.map(pick).join('; '))}. ${esc(pick(x.why))}</p>`).join('');
    $('#dcFactsSum').textContent = T('Every fact ({n})', { n: fmt(fx.facts) });
    const more = $('#dcFactsMore');
    more.addEventListener('toggle', () => {
      if (!more.open || more.dataset.loaded) return;
      more.dataset.loaded = '1';
      $('#dcFacts').innerHTML = `<tbody><tr><td>${esc(T('Loading…'))}</td></tr></tbody>`;
      const name = {}; topics.forEach(t => { name[t.id] = pick(t.name); });
      fetchJson('data/data_facts.json').then(df => {
        const by = {}; for (const x of df.list || []) (by[x.topic] = by[x.topic] || []).push(x);
        const row = (x) => `<tr><th scope="row">${x.doc ? `<a href="dictionary.html#${encodeURIComponent(x.doc)}">${esc(pick(x.label))}</a>` : esc(pick(x.label))}</th><td>${x.place ? esc(`${x.place}, ${x.year}`) : '—'}</td><td>${esc(pick(x.says))}</td><td class="dc-res">${esc(DataChecks.valueText(x.published, x.unit, fmt))}</td><td>${okChip(x.ok)}</td><td>${src(x.source)}<br><small>${esc(T('Read {date}', { date: x.read }))}</small></td></tr>`;
        $('#dcFacts').innerHTML = `<caption class="sr-only">${esc(T('Facts from the source'))}</caption><thead><tr><th scope="col">${esc(T('Dataset'))}</th><th scope="col">${esc(T('Place and year'))}</th><th scope="col">${esc(T('What the source says'))}</th><th scope="col">${esc(T('Published'))}</th><th scope="col">${esc(T('Result'))}</th><th scope="col">${esc(T('Source'))}</th></tr></thead>`
          + (topics.filter(t => by[t.id]).map(t => `<tbody><tr class="dc-group"><th scope="rowgroup" colspan="6">${esc(name[t.id])}</th></tr>${by[t.id].map(row).join('')}</tbody>`).join('') || `<tbody><tr><td colspan="6">${esc(T('No facts yet.'))}</td></tr></tbody>`);
      }, e => { delete more.dataset.loaded; $('#dcFacts').innerHTML = `<tbody><tr><td>${esc(T('The list of facts could not be loaded ({error}). Check your connection and try again.', { error: e.message }))}</td></tr></tbody>`; });
    });
    $('#dcFactsHead').hidden = !fx.facts;
    const sp = dc.spot || { list: [] }, RES = { right: ['check_circle', 'cleared', T('Agrees')], wrong: ['error', 'open', T('Differs')], cannot_tell: ['help', 'unstated', T('Cannot tell from the source')] };
    const spChip = (x) => { const r = RES[x.result]; if (!r) return esc(T('Not yet checked')); return `<span class="dm-st ${r[1]}"><span class="ms-icon" aria-hidden="true">${r[0]}</span>${esc(r[2])}</span>` + (x.issue ? `<br><small><a href="${esc(x.issue)}" rel="noopener">${esc(T('Report'))}</a></small>` : ''); };
    const cnt = (r) => sp.list.filter(x => x.result === r).length;
    $('#dcSpotLede').textContent = T('Each month a draw that anyone can repeat picks {n} published figures, and a person compares each with its source: right, wrong or cannot tell from the source. Figures the site features are drawn more often, and every source at least once a year. A wrong figure is reported and, once fixed, goes to the list of corrections.', { n: fmt(sp.size || 20) });
    $('#dcSpotStatus').textContent = !sp.month ? '' : sp.reviewed ? T('{month}: drawn {drawn}, reviewed {reviewed} ({role}): {r} right, {w} wrong, {c} cannot tell from the source.', { month: sp.month, drawn: sp.drawn, reviewed: sp.reviewed, role: pick(sp.reviewer_role), r: fmt(cnt('right')), w: fmt(cnt('wrong')), c: fmt(cnt('cannot_tell')) }) : T('{month}: drawn {drawn}, not yet reviewed.', { month: sp.month, drawn: sp.drawn });
    $('#dcSpot').innerHTML = `<caption class="sr-only">${esc(T('Monthly spot check'))}</caption><thead><tr><th scope="col">#</th><th scope="col">${esc(T('Dataset'))}</th><th scope="col">${esc(T('Place and year'))}</th><th scope="col">${esc(T('Published'))}</th><th scope="col">${esc(T('Source'))}</th><th scope="col">${esc(T('Result'))}</th></tr></thead>`
      + `<tbody>${sp.list.map(x => `<tr><td>${x.n}</td><th scope="row">${x.doc ? `<a href="dictionary.html#${encodeURIComponent(x.doc)}">${esc(pick(x.label))}</a>` : esc(pick(x.label))}</th><td>${esc(`${x.place}, ${x.year}`)}</td><td class="dc-res">${esc(DataChecks.valueText(x.value, x.unit, fmt))}</td><td>${x.source.url ? `<a href="${esc(x.source.url)}" rel="noopener">${esc(x.source.name)}</a>` : esc(x.source.name)}</td><td>${spChip(x)}</td></tr>`).join('')}</tbody>`;
    $('#dcSpotHead').hidden = !sp.month;
    $('#dcFlags').innerHTML = `<caption class="sr-only">${esc(T('Flags reviewed'))}</caption><thead><tr><th scope="col">${esc(T('Dataset'))}</th><th scope="col">${esc(T('Check'))}</th><th scope="col">${esc(T('Years'))}</th><th scope="col">${esc(T('Reason'))}</th><th scope="col">${esc(T('How it was checked'))}</th><th scope="col">${esc(T('Status'))}</th></tr></thead>`
      + `<tbody>${flags.map(f => `<tr><th scope="row">${ds(f)}</th><td>${esc(name[f.rule] || f.rule)}</td><td class="dc-yrs">${esc(DataChecks.periodsText(f.periods) || T('All'))}</td><td>${esc(pick(f.reason) || '—')}</td><td>${esc(pick(f.checked) || '—')}${f.date ? `<br><small>${esc(T('Reviewed {date}', { date: f.date }))}</small>` : ''}</td><td>${chip(f.status)}</td></tr>`).join('') || `<tr><td colspan="6">${esc(T('No flags.'))}</td></tr>`}</tbody>`;
    $('#dcFlagsHead').hidden = !flags.length;
    const REPORTS = 'https://github.com/Foundation-for-Puerto-Rico/pr-data-observatory/issues?q=is%3Aissue+in%3Atitle+%22Wrong+figure%22';
    $('#dcReport').innerHTML = esc(T('Anyone can report a figure that seems wrong, with a short public form on GitHub (it needs a free account). A person compares the figure with its source and answers there; a wrong figure is fixed and added to the corrections below.'))
      + `<br>${typeof reportLink === 'function' ? reportLink(T('Data management')) : ''}<a class="dc-reports" href="${REPORTS}" target="_blank" rel="noopener">${esc(T('See the reports'))}</a>`;
    const co = dc.corrections || [];
    $('#dcCorrLede').textContent = co.length ? T('Every correction of a published figure, or of how one is worked out, since {date}: what was wrong, what it is now, how it was found and the change that fixed it. Newest first.', { date: co[0].date }) : '';
    $('#dcCorr').innerHTML = `<caption class="sr-only">${esc(T('Corrections'))}</caption><thead><tr><th scope="col">${esc(T('Date'))}</th><th scope="col">${esc(T('Figure'))}</th><th scope="col">${esc(T('Was'))}</th><th scope="col">${esc(T('Now'))}</th><th scope="col">${esc(T('How it was found'))}</th><th scope="col">${esc(T('Change'))}</th></tr></thead>`
      + `<tbody>${co.slice().reverse().map(c => `<tr><td class="dc-yrs">${esc(c.date)}</td><th scope="row">${c.doc ? `<a href="dictionary.html#${encodeURIComponent(c.doc)}">${esc(pick(c.label))}</a>` : esc(pick(c.label))}</th><td>${esc(pick(c.was))}</td><td>${esc(pick(c.now))}</td><td>${esc(pick(c.found))}</td><td><a href="${esc(c.change)}" rel="noopener">#${esc(c.change.split('/').pop())}</a></td></tr>`).join('')}</tbody>`;
    $('#dcCorrHead').hidden = !co.length;
    // the section pushed the sections after it down: a link to one of them scrolls to it again
    const h = location.hash.slice(1), el = h && document.getElementById(h), sec = el && el.closest('.d-block');
    if (sec && (sec.id === 'checks' || ($('#checks').compareDocumentPosition(sec) & Node.DOCUMENT_POSITION_FOLLOWING))) el.scrollIntoView({ block: 'start' });
  }
  fetchJson('data/data_checks.json').then(render, fail);
};
