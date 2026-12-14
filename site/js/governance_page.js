/* PR Data Observatory: the Data governance page (governance.html; docs/governance.md, section 8). The policy is the page's own text; this fills
   "Where the rules stand" from two published files: the state of the registers that dictionary.py writes into data/dictionary_summary.json
   ("governance", counted by governance.py; the clock on source terms is counted here, on the reader's day) and the data checks of data/data_checks.json. It then fills "Licenses and reuse" from
   data/licences.json (governance.py, from the register of licenses) and, from the same file, "Sources that state no license". Last it says in
   "Data standards" how many standards are required and met, from data/data_standards.json (tests/data_standards.js). Without this script the page
   still shows the policy. */
const Governance = (function () {
  'use strict';
  const CHECK_ORDER = ['verified', 'link-works-licence-stated', 'link-works', 'link-works-licence-unclear', 'unreachable', 'unchecked', 'none'];
  // what the last check of a source's link and terms found (sources.json, "verified.status")
  const CHECK_LABEL = () => ({ verified: T('Link and license checked'), 'link-works-licence-stated': T('Link works; license stated'), 'link-works': T('Link works'),
    'link-works-licence-unclear': T('Link works; license wording unclear'), unreachable: T('Link did not respond when checked'), unchecked: T('Not yet checked'), none: T('No check recorded') });
  // why a file was withdrawn (dictionary_src/withdrawals.json, "reason"; governance.WITHDRAWAL_REASONS)
  const WITHDRAWAL_LABEL = () => ({ privacy: T('Privacy'), licence: T('License or terms'), 'publisher-request': T('Request of the publisher'),
    'person-request': T('Request of a person'), retired: T('Retired'), error: T('Published by mistake') });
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
          + (w.not_compared ? ' ' + esc(Tn(w.not_compared, 'A program cannot compare {n} page: a person reads it.', 'A program cannot compare {n} pages: a person reads them.')) : '')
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
    if (Array.isArray(g.withdrawals)) {   // the register of withdrawals (docs/withdrawals.md; docs/governance.md, rule 4.9)
      const W = WITHDRAWAL_LABEL(), w = g.withdrawals;
      rows.push({ id: 'withdrawals', label: T('Files withdrawn from the site'),
        html: !w.length ? esc(T('No published file has been withdrawn.'))
          : esc(Tn(w.length, '{n} withdrawal', '{n} withdrawals')) + '.<br>' + w.map(x => `${esc(I18N.date(x.date))} · <b>${esc(W[x.reason] || x.reason)}</b> · `
            + `${x.files.map(n => '<code>' + esc(n) + '</code>').join(', ')}. ${esc(L(x.note))} ${link(esc(x.change), T('The change'))}`).join('<br>') });
    }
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

  /** What the page says above the list of the sources that state no license: how many there are, in how many published files, and whether FPR
      has adopted a position on them. `u` is the "unstated" object of data/licences.json. A position is FPR's: the register holds it or not. */
  function unstatedLead(u) {
    const kinds = (u && u.kinds) || [], done = kinds.filter(k => k.position).length;
    const state = !done ? T('Foundation for Puerto Rico has not adopted a position on the use of these sources.')
      : done === kinds.length ? T('Foundation for Puerto Rico has adopted a position for each kind of publisher.')
        : T('Foundation for Puerto Rico has adopted a position for {n} of {m} kinds of publisher.', { n: fmt(done), m: fmt(kinds.length) });
    return Tn(u.sources, '{n} data source states no license.', '{n} data sources state no license.') + ' '
      + Tn(u.files, '{n} published file holds data from at least one of them.', '{n} published files hold data from at least one of them.') + ' ' + state;
  }
  /** "Sources that state no license": one block for each kind of publisher, with its sources: what each publisher states, the day its terms were
      last checked and the published files with its data. A kind shows FPR's position only when the register holds one. */
  function unstatedBlocks(u) {
    return ((u && u.kinds) || []).map(k => {
      const src = k.sources || [], p = k.position;
      const rows = src.map(s => `<tr data-source="${esc(s.id)}"><th scope="row">${link('dictionary.html#src-' + esc(s.id), s.name)}</th><td>${esc(L(s.says))}`
        + `<span class="gv-credit">${s.read ? esc(T('Checked on {date}.', { date: I18N.date(s.read) })) + ' ' : ''}`
        + esc(s.files ? Tn(s.files, 'In {n} published file.', 'In {n} published files.') : T('In no published file.')) + '</span></td></tr>').join('');
      return `<details class="gv-lic" data-kind="${esc(k.id)}"><summary><b>${esc(L(k.name))}</b> <span class="gv-n">${esc(Tn(src.length, '{n} source', '{n} sources'))}</span>`
        + (p ? '' : ` <span class="gv-open">${esc(T('No position adopted'))}</span>`) + '</summary>'
        + (p ? `<p><b>${esc(T('FPR\'s position, adopted on {date}', { date: I18N.date(p.date) }))}.</b> ${esc(L(p.basis))}</p>` : '')
        + `<div class="tbl-wrap"><table class="pt gv-tbl"><thead><tr><th scope="col">${esc(T('Source'))}</th><th scope="col">${esc(T('What its publisher states'))}</th></tr></thead><tbody>${rows}</tbody></table></div></details>`;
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
  /** How many standards are required and how many of those every file meets, counted as the Data management page counts them. */
  function standardsLead(ds) {
    const rules = ds.rules || [], req = rules.filter(r => r.checked), open = (r) => (r.exceptions || []).some(g => !g.reason);
    const met = req.filter(r => r.met === r.of && !open(r)).length, b = { b: fmt(req.length - met) };
    return T('{n} standards are measured on every proposed change to the Observatory: {c} required and {o} counted.', { n: fmt(rules.length), c: fmt(req.length), o: fmt(rules.length - req.length) }) + ' '
      + (met === req.length ? T('Every file and series meets the {c} required standards.', { c: fmt(req.length) })
        : T('Every file and series meets {a} of the {c} required standards.', { a: fmt(met), c: fmt(req.length) }) + ' '
          + (req.some(open) ? T('In the other {b}, some files differ.', b) : T('In the other {b}, some files differ, each for a stated reason.', b)));
  }
  async function drawStandards() {
    const el = document.getElementById('govStd');
    if (!el) return;
    try { el.textContent = standardsLead(await fetchJson('data/data_standards.json')); } catch (e) { el.textContent = T('The results could not be loaded. Reload the page to try again.'); }
  }
  /** The list of licenses is read after the figures above are drawn; the list of the sources that state no license comes in the same file. */
  async function drawLicences() {
    const box = document.getElementById('govLic'), none = document.getElementById('govNoLic');
    if (!box) return;
    try {
      const t = await fetchJson('data/licences.json');
      box.innerHTML = licenceBlocks(t);
      if (none && t.unstated) {
        document.getElementById('govNoLicLead').textContent = unstatedLead(t.unstated);
        none.innerHTML = unstatedBlocks(t.unstated);
      }
    } catch (e) {
      const msg = T('The list could not be loaded. Reload the page to try again.');
      document.getElementById('govLicWait').textContent = msg;
      if (none) document.getElementById('govNoLicWait').textContent = msg;
    }
  }
  if (typeof document !== 'undefined' && document.getElementById && document.getElementById('govRows')) draw().then(drawLicences, drawLicences).then(drawStandards, drawStandards);
  return { runsOut, clock, parts, registerRows, checkRows, licenceBlocks, unstatedLead, unstatedBlocks, standardsLead, draw, drawLicences, drawStandards };
})();
