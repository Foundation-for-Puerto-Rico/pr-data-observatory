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
  /** A rule's result: passed, or how many flagged datasets are explained, to fix and not yet reviewed. */
  function result(rule) {
    return rule.datasets ? { passed: false, explained: rule.explained || 0, to_fix: rule.to_fix || 0, new: rule.new || 0 } : { passed: true };
  }
  return { periodsText, result };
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
    $('#dcStatus').innerHTML = esc(T('Results last changed on {date}: {n} of {m} rules passed; {f} datasets flagged.', { date: dc.changed, n: fmt(rules.filter(r => !r.datasets).length), m: fmt(rules.length), f: fmt(flags.length) }))
      + (toFix ? ' ' + esc(Tn(toFix, '{n} of them differs from its source and is to be fixed.', '{n} of them differ from their sources and are to be fixed.')) : '')
      + (fresh ? ' ' + esc(Tn(fresh, '{n} is not yet reviewed.', '{n} are not yet reviewed.')) : '');
    $('#dcRules').innerHTML = `<caption class="sr-only">${esc(T('The rules of the data checks and their results'))}</caption><thead><tr><th scope="col">${esc(T('Check'))}</th><th scope="col">${esc(T('What it tests'))}</th><th scope="col">${esc(T('Result'))}</th></tr></thead>`
      + `<tbody>${rules.map(r => `<tr><th scope="row">${esc(pick(r.name))}</th><td>${esc(pick(r.what))}</td><td class="dc-res">${resultCell(r)}</td></tr>`).join('')}</tbody>`;
    const ds = (f) => `<a href="${f.doc ? `dictionary.html#${encodeURIComponent(f.doc)}` : `dictionary.html?q=${encodeURIComponent(f.key)}#browse`}">${esc(pick(f.label))}</a>`;
    $('#dcFlags').innerHTML = `<caption class="sr-only">${esc(T('Flags reviewed'))}</caption><thead><tr><th scope="col">${esc(T('Dataset'))}</th><th scope="col">${esc(T('Check'))}</th><th scope="col">${esc(T('Years'))}</th><th scope="col">${esc(T('Reason'))}</th><th scope="col">${esc(T('How it was checked'))}</th><th scope="col">${esc(T('Status'))}</th></tr></thead>`
      + `<tbody>${flags.map(f => `<tr><th scope="row">${ds(f)}</th><td>${esc(name[f.rule] || f.rule)}</td><td class="dc-yrs">${esc(DataChecks.periodsText(f.periods) || T('All'))}</td><td>${esc(pick(f.reason) || '—')}</td><td>${esc(pick(f.checked) || '—')}${f.date ? `<br><small>${esc(T('Reviewed {date}', { date: f.date }))}</small>` : ''}</td><td>${chip(f.status)}</td></tr>`).join('') || `<tr><td colspan="6">${esc(T('No flags.'))}</td></tr>`}</tbody>`;
    $('#dcFlagsHead').hidden = !flags.length;
    // the section pushed the sections after it down: a link to one of them scrolls to it again
    const h = location.hash.slice(1), el = h && document.getElementById(h), sec = el && el.closest('.d-block');
    if (sec && (sec.id === 'checks' || ($('#checks').compareDocumentPosition(sec) & Node.DOCUMENT_POSITION_FOLLOWING))) el.scrollIntoView({ block: 'start' });
  }
  fetchJson('data/data_checks.json').then(render, fail);
};
