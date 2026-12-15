/* The "Data standards" section of the Data management page (decision 135, step 2; docs/data-management.md, "Data standards").
   datamgmt.js loads it after the page is ready, with its Spanish module 'standards'. It reads data/data_standards.json (node tests/data_standards.js):
   the twelve standards, how many files, series or records meet each, and the files that break a required standard with the reason stated for each. */
const DataStandards = (() => {
  'use strict';
  /** A standard's state: 'met' (every file or series meets it), 'exceptions' (some break it, each with a stated reason),
      'new' (one breaks it with no reason yet) or 'counted' (not required yet: the field it needs is not in every file). */
  function state(r) {
    if (!r.checked) return 'counted';
    if ((r.exceptions || []).some(g => !g.reason)) return 'new';
    return r.met === r.of ? 'met' : 'exceptions';
  }
  /** How many files or series break a required standard. One that breaks it for two reasons counts once. */
  const broken = (r) => r.of - r.met;
  /** The required standards by state: { required, met, exceptions }. */
  function summary(rules) {
    const req = (rules || []).filter(r => r.checked);
    return { required: req.length, met: req.filter(r => state(r) === 'met').length, exceptions: req.filter(r => state(r) !== 'met').length };
  }
  return { state, broken, summary };
})();

if (typeof module !== 'undefined' && module.exports) module.exports = DataStandards;
else DataStandards.start = function () {
  const LANG = I18N.lang, pick = (o) => o ? (o[LANG] || o.en) : '';
  const COUNT = {
    files: (a, b) => T('{a} of {b} files', { a, b }), series: (a, b) => T('{a} of {b} series', { a, b }),
    records: (a, b) => T('{a} of {b} file records', { a, b }), sources: (a, b) => T('{a} of {b} source records', { a, b }), lists: (a, b) => T('{a} of {b} lists of classes', { a, b }), subjects: (a, b) => T('{a} of {b} subjects that more than one source measures', { a, b }),
  };
  const chip = (cls, icon, label) => `<span class="dm-st ${cls}"><span class="ms-icon" aria-hidden="true">${icon}</span>${esc(label)}</span>`;
  const fail = (e) => { $('#dsRules').innerHTML = `<tbody><tr><td>${esc(T('The data standards could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</td></tr></tbody>`; };
  function resultCell(r) {
    const s = DataStandards.state(r), count = r.of && COUNT[r.unit] ? esc(COUNT[r.unit](fmt(r.met), fmt(r.of))) : '';
    if (s === 'met') return chip('cleared', 'check_circle', T('Met')) + (count ? `<br>${count}` : '');
    if (s === 'counted') return (count || esc(T('None registered'))) + `<br><small>${esc(T('Counted, not yet required'))}</small>`;
    return count + `<br><small>${esc(s === 'new' ? T('Some have no stated reason yet') : Tn(DataStandards.broken(r), '{n} with a stated reason', '{n} with a stated reason'))}</small>`;
  }
  /** Rule 8: the series with blanks, how many say why, and the list of statuses with their SDMX code (decision 135, step 6). */
  function statusBlock(b) {
    if (!b) return '';
    const row = (x) => `<li><b>${esc(pick(x.name))}</b> (${esc(x.sdmx ? T('SDMX code {c}', { c: x.sdmx }) : T('no SDMX code'))}): ${esc(pick(x.means))} ${esc([x.series ? Tn(x.series, '{n} series', '{n} series') : '', x.files ? Tn(x.files, '{n} file', '{n} files') : ''].filter(Boolean).join(', ') || T('No series on the map yet.'))}</li>`;
    return `<p class="ds-why">${esc(T('Of the {a} series with blanks, {b} say why. Each blank, and each value of a special kind, takes one status from this list:', { a: fmt(b.of), b: fmt(b.said) }))}</p>`
      + `<details class="ds-items" id="value-status"><summary>${esc(Tn(b.statuses.length, '{n} status', '{n} statuses'))}</summary><ul class="ds-status">${b.statuses.map(row).join('')}</ul></details>`;
  }
  function whyCell(r) {
    if (!r.checked) return esc(pick(r.open)) || '—';
    if (r.blanks) return statusBlock(r.blanks) + whyList(r);
    return whyList(r);
  }
  function whyList(r) {
    const many = (n) => r.unit === 'series' ? Tn(n, '{n} series', '{n} series') : r.unit === 'lists' ? Tn(n, '{n} list', '{n} lists') : r.unit === 'subjects' ? Tn(n, '{n} subject', '{n} subjects') : Tn(n, '{n} file', '{n} files');
    return (r.exceptions || []).map(g => `<p class="ds-why">${esc(g.reason ? pick(g.reason) : T('No reason stated yet.'))}</p><details class="ds-items"><summary>${esc(many(g.items.length))}</summary><p>${g.items.map(esc).join(', ')}</p></details>`).join('') || '—';
  }
  function render(ds) {
    const rules = ds.rules || [], sum = DataStandards.summary(rules);
    $('#dsLede').textContent = T('{n} standards make figures from different sources comparable: the same codes for places, and one way to write a date, a unit and a missing value. A check measures each standard on the {files} published JSON and GeoJSON files and on the {series} series the map loads, on every proposed change to the observatory. {c} standards are required today: a file that breaks one stops the change until the file is fixed or its reason is stated here. The other {o} are counted until every file has the field they need.',
      { n: fmt(rules.length), files: fmt(ds.files), series: fmt(ds.series), c: fmt(sum.required), o: fmt(rules.length - sum.required) });
    $('#dsStatus').textContent = T('Results last changed on {date}. Every file and series meets {a} of the {c} required standards. In the other {b}, some files differ, each for a reason stated in the table.', { date: ds.changed, a: fmt(sum.met), c: fmt(sum.required), b: fmt(sum.exceptions) });
    $('#dsMore').innerHTML = `${esc(T('The data dictionary explains each standard:'))} <a href="dictionary.html#methods.std_overview">${esc(T('Data standards'))}</a>`;
    $('#dsRules').innerHTML = `<caption class="sr-only">${esc(T('The data standards and how many files meet each'))}</caption><thead><tr><th scope="col">${esc(T('Standard'))}</th><th scope="col">${esc(T('What it asks'))}</th><th scope="col">${esc(T('Result'))}</th><th scope="col">${esc(T('What differs'))}</th></tr></thead>`
      + `<tbody>${rules.map(r => `<tr><th scope="row">${r.n}. ${esc(pick(r.name))}</th><td>${esc(pick(r.what))}</td><td class="dc-res">${resultCell(r)}</td><td class="ds-diff">${whyCell(r)}</td></tr>`).join('')}</tbody>`;
    // the section pushed the sections after it down: a link to it or to one of them scrolls there again
    const h = location.hash.slice(1), el = h && document.getElementById(h), sec = el && el.closest('.d-block'), me = $('#standards');
    if (sec && (sec === me || (me.compareDocumentPosition(sec) & Node.DOCUMENT_POSITION_FOLLOWING))) el.scrollIntoView({ block: 'start' });
  }
  fetchJson('data/data_standards.json').then(render, fail);
};
