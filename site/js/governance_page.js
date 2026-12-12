/* PR Data Observatory: the Data governance page (governance.html; docs/governance.md, section 8). The policy is the page's own text; this fills
   "Where the rules stand" from two published files: the state of the registers that dictionary.py writes into data/dictionary_summary.json
   ("governance", counted by governance.py; the clock on source terms is counted here, on the reader's day) and the data checks of data/data_checks.json. It then fills "Licenses and reuse" from
   data/licences.json (governance.py, from the register of licenses). Without this script the page still shows the policy. */
const Governance = (function () {
  'use strict';
  const CHECK_ORDER = ['verified', 'link-works-licence-stated', 'link-works', 'link-works-licence-unclear', 'unreachable', 'unchecked', 'none'];
  // what the last check of a source's link and terms found (sources.json, "verified.status")
  const CHECK_LABEL = () => ({ verified: T('Link and license checked'), 'link-works-licence-stated': T('Link works; license stated'), 'link-works': T('Link works'),
    'link-works-licence-unclear': T('Link works; license wording unclear'), unreachable: T('Link did not respond when checked'), unchecked: T('Not yet checked'), none: T('No check recorded') });
  const REVIEW_LABEL = () => ({ compliance: T('Compliance'), licence: T('License'), pii: T('Personal data') });

  /** The last day a check made on `day` ("2026-10-03") counts: the same day `months` later, or the 28th when that month has no such day
      (source_terms.py, runs_out). */
  function runsOut(day, months) {
    const y = +day.slice(0, 4), m = +day.slice(5, 7) - 1 + months, d = +day.slice(8, 10), t = new Date(y, m, d);
    return t.getDate() === d ? t : new Date(y, m, 28);
  }
  /** The clock on source terms on the reader's day. `c` is { months, warn_days, by_day: { "2026-10-03": 70 } }: the checks counted by their day.
      Returns how many are in date (`ok`), how many of those run out within `warn_days` (`soon`), how many have run out (`out`), and the first
      day one of the checks in date runs out (`first`, a Date, or null). */
  function clock(c, today) {
    const t0 = new Date(today.getFullYear(), today.getMonth(), today.getDate()), r = { ok: 0, soon: 0, out: 0, first: null };
    for (const [day, n] of Object.entries((c && c.by_day) || {})) {
      const due = runsOut(day, c.months), left = Math.round((due - t0) / 864e5);
      if (left < 0) { r.out += n; continue; }
      r.ok += n;
      if (left <= c.warn_days) r.soon += n;
      if (!r.first || due < r.first) r.first = due;
    }
    return r;
  }
  /** "Label: 12 · Other label: 3", in the order given, then any other key; a count of zero is left out. */
  function parts(counts, labels, order) {
    const keys = (order || Object.keys(labels)).filter(k => counts && counts[k]).concat(Object.keys(counts || {}).filter(k => !(order || Object.keys(labels)).includes(k) && counts[k]));
    return keys.map(k => `${esc(labels[k] || k)}: <b>${fmt(counts[k])}</b>`).join(' · ');
  }
  const link = (href, text) => `<a href="${href}">${esc(text)}</a>`;

  /** The rows of the registers: each { id, label, html }. `g` is the "governance" object of dictionary_summary.json. */
  function registerRows(g, today) {
    const s = g.sources, f = g.files, lic = LICENCE_LABEL(), rev = REVIEW_LABEL(), rows = [];
    rows.push({ id: 'sources', label: T('Data sources, by license class'),
      html: `${esc(Tn(s.data, '{n} data source', '{n} data sources'))}. ${parts(s.by_class, lic)}. ${link('dictionary.html#sources', T('Sources and licenses'))}` });
    const span = s.oldest_check ? ' ' + esc(T('The checks on record run from {first} to {last}.', { first: I18N.date(s.oldest_check), last: I18N.date(s.latest_check) })) : '';
    rows.push({ id: 'checks', label: T('Last check of each source\'s link and terms'), html: `${parts(s.checks, CHECK_LABEL(), CHECK_ORDER)}.${span}` });
    if (s.clock) {   // the 12-month rule, counted on the reader's day (docs/governance.md, rule 4.1)
      const k = clock(s.clock, today), none = s.clock.none || 0;
      rows.push({ id: 'clock', label: T('Clock on source terms'),
        html: esc(T('A check counts for {n} months.', { n: fmt(s.clock.months) })) + ' ' + esc(T('{n} of {m} checks are in date.', { n: fmt(k.ok), m: fmt(s.data) }))
          + (k.first ? ' ' + esc(T('The first runs out on {date}.', { date: I18N.date(k.first) })) : '')
          + (k.soon ? ' ' + esc(Tn(k.soon, '{n} runs out in the next {d} days.', '{n} run out in the next {d} days.', { d: fmt(s.clock.warn_days) })) : '')
          + (k.out ? ' <b>' + esc(Tn(k.out, '{n} check has run out.', '{n} checks have run out.')) + '</b>' : '')
          + (none ? ' <b>' + esc(Tn(none, '{n} source has no check on record.', '{n} sources have no check on record.')) + '</b>' : '') });
    }
    if (s.watch) {   // the daily comparison of each terms page with what it said when last recorded (source_terms.py)
      const w = s.watch;
      rows.push({ id: 'watch', label: T('Terms pages compared each day'),
        html: esc(T('{n} of {m} pages of licenses and terms are compared each day with what they said when last recorded.', { n: fmt(w.compared), m: fmt(w.pages) }))
          + (w.not_compared ? ' ' + esc(Tn(w.not_compared, '{n} page refuses programs or shows its text only in a browser: a person reads it.', '{n} pages refuse programs or show their text only in a browser: a person reads them.')) : '')
          + (w.no_page ? ' ' + esc(Tn(w.no_page, '{n} source names no such page.', '{n} sources name no such page.')) : '') });
    }
    rows.push({ id: 'files', label: T('Published files, by license class'),
      html: `${esc(Tn(f.records, '{n} file', '{n} files'))}. ${parts(f.by_class, lic)}. ${link('data-management.html#files', T('Data management'))}` });
    const open = parts(f.reviews.open, rev), cleared = parts(f.reviews.cleared, rev);
    rows.push({ id: 'reviews', label: T('Reviews of published files'),
      html: `<b>${esc(T('Open reviews'))}</b>. ${open || esc(T('No review'))}.<br><b>${esc(T('Cleared reviews'))}</b>. ${cleared || esc(T('No review'))}.` });
    const fl = f.flags || {};
    if (fl['federal-grant'] || fl['counts-only']) rows.push({ id: 'flags', label: T('Files with sensitive content'),
      html: `${esc(T('Federal grant content'))}: <b>${fmt(fl['federal-grant'] || 0)}</b> · ${esc(T('Counted, not drawn or named'))}: <b>${fmt(fl['counts-only'] || 0)}</b>` });
    return rows;
  }
  /** The rows of the data checks. `d` is data_checks.json. */
  function checkRows(d) {
    const rows = [], facts = d.facts || {}, sp = d.spot, corr = d.corrections || [], flags = d.flags || [];
    // A record of `flags` is a dataset that a rule flags, with the state of its review: the words of the Data checks section (datachecks.js).
    const st = (s) => flags.filter(f => f.status === s).length;
    const states = [st('explained') ? Tn(st('explained'), '{n} explained', '{n} explained') : '', st('to_fix') ? Tn(st('to_fix'), '{n} to fix', '{n} to fix') : '',
      st('new') ? Tn(st('new'), '{n} not yet reviewed', '{n} not yet reviewed') : ''].filter(Boolean);
    rows.push({ id: 'rules', label: T('Consistency rules'),
      html: esc(T('{r} rules on {s} series.', { r: fmt((d.rules || []).length), s: fmt(d.series) })) + ' ' + esc(Tn(flags.length, '{n} dataset flagged', '{n} datasets flagged'))
        + (states.length ? ': ' + esc(states.join(' · ')) : '') + '. ' + link('data-management.html#checks', T('Data checks')) });
    if (facts.facts != null) rows.push({ id: 'facts', label: T('Facts from the source'),
      html: esc(T('{a} of {n} figures agree with what their publishers state.', { a: fmt(facts.agree), n: fmt(facts.facts) })) });
    if (sp) {
      const m = I18N.date(new Date(+sp.month.slice(0, 4), +sp.month.slice(5, 7) - 1, 1), { year: 'numeric', month: 'long' }), month = m.charAt(0).toUpperCase() + m.slice(1);   // Spanish months are lower case: this one starts the sentence
      const drawn = T('{month}: {n} figures drawn on {date}.', { month, n: fmt(sp.size), date: I18N.date(sp.drawn) });
      rows.push({ id: 'spot', label: T('Monthly sample'), html: esc(drawn) + ' ' + esc(sp.reviewed ? T('Reviewed on {date}.', { date: I18N.date(sp.reviewed) }) : T('Not reviewed yet.')) });
    }
    const last = corr.map(c => c.date).filter(Boolean).sort().pop();
    rows.push({ id: 'corrections', label: T('Corrections'),
      html: esc(Tn(corr.length, '{n} correction published.', '{n} corrections published.')) + (last ? ' ' + esc(T('The latest is of {date}.', { date: I18N.date(last) })) : '') });
    return rows;
  }
  const tr = (r) => `<tr data-row="${r.id}"><th scope="row">${esc(r.label)}</th><td>${r.html}</td></tr>`;

  /** The text of a record in the page's language ({ en, es }); English when the other is missing. */
  const L = (v) => (v && (v[I18N.lang] || v.en)) || '';
  /** "Licenses and reuse": one block for each license or set of terms of data/licences.json, with the sources under it. */
  function licenceBlocks(t) {
    const lead = (label, text) => `<b>${esc(label)}.</b> ${esc(text)}`;
    return (t.licences || []).map(l => {
      const src = l.sources || [], links = [`<a href="${esc(l.url)}" target="_blank" rel="noopener">${esc(T('Official text'))}</a>`];
      if (l.text) links.push(link(esc(l.text), T('Copy kept with the Observatory')));
      const rows = src.map(s => `<tr data-source="${esc(s.id)}"><th scope="row">${link('dictionary.html#src-' + esc(s.id), s.name)}</th><td>${esc(L(s.met))}`
        + (s.also ? '<br>' + lead(T('Its publisher also asks'), L(s.also)) : '') + (s.open ? '<br>' + lead(T('Not settled'), L(s.open)) : '')
        + (s.credit ? `<span class="gv-credit">${lead(T('Credit line'), s.credit)}</span>` : '') + '</td></tr>').join('');
      return `<details class="gv-lic" data-lic="${esc(l.id)}"><summary><b>${esc((I18N.lang === 'es' && l.name_es) || l.name)}</b> <span class="gv-n">${esc(Tn(src.length, '{n} source', '{n} sources'))}</span>`
        + (src.some(s => s.open) ? ` <span class="gv-open">${esc(T('Not settled'))}</span>` : '') + '</summary>'
        + `<p>${links.join(' · ')} · ${esc(T('Read on {date}.', { date: I18N.date(l.read) }))}</p><p>${lead(T('What it asks'), L(l.asks))}</p><p>${lead(T('To reuse the data'), L(l.reuse))}</p>`
        + `<div class="tbl-wrap"><table class="pt gv-tbl"><thead><tr><th scope="col">${esc(T('Source'))}</th><th scope="col">${esc(T('Where the Observatory meets it'))}</th></tr></thead><tbody>${rows}</tbody></table></div></details>`;
    }).join('');
  }

  async function draw() {
    const body = document.getElementById('govRows'), table = document.getElementById('govState'), wait = document.getElementById('govWait');
    const rep = document.getElementById('govReport');
    if (rep) rep.innerHTML = Th('{link}: the form for a figure that does not match its source.', { link: I18N.raw(`<a class="report-link" href="${esc(REPORT_URL)}" target="_blank" rel="noopener">${esc(T('Report a wrong figure'))}</a>`) });
    if (!body) return;
    try {
      const sum = await fetchJson('data/dictionary_summary.json');
      if (!sum.governance) throw new Error('no governance summary');
      body.innerHTML = registerRows(sum.governance, new Date()).map(tr).join('');
      table.hidden = false;
    } catch (e) { wait.textContent = T('The figures could not be loaded. Reload the page to try again.'); return; }
    try {
      const dc = await fetchJson('data/data_checks.json');
      body.insertAdjacentHTML('beforeend', checkRows(dc).map(tr).join(''));
    } catch (e) { /* the registers' rows stay; the data checks have their own section on the Data management page */ }
  }
  /** The list of licenses is read after the figures above are drawn. */
  async function drawLicences() {
    const box = document.getElementById('govLic');
    if (!box) return;
    try { box.innerHTML = licenceBlocks(await fetchJson('data/licences.json')); }
    catch (e) { document.getElementById('govLicWait').textContent = T('The list could not be loaded. Reload the page to try again.'); }
  }
  if (typeof document !== 'undefined' && document.getElementById && document.getElementById('govRows')) draw().then(drawLicences, drawLicences);
  return { runsOut, clock, parts, registerRows, checkRows, licenceBlocks, draw, drawLicences };
})();
