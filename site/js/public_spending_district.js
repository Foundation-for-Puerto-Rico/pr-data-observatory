/* Public spending, section 10: My legislative district (HANDOFF decision 127, step 4; docs/spending.md, "By legislative district"). Loaded by public_spending.js
   when the section comes near or the address has pd=, with its Spanish module 'district'. Reads data/spending_district.json (district_view.py).

   The money is published by municipio. A municipio wholly inside a district gives it all its money; a municipio split between districts gives each the
   share of its 2020 Census residents who live there, an estimate the section names beside every figure. The four measures are never added together. */
(function (root) {
  'use strict';
  let C, D, mi = 3;
  const LABEL = [
    (y) => C.T('Capital plan, fiscal years {a} to {b} (planned)', { a: y.plan[0], b: y.plan[1] }),
    (y) => C.T('Disaster recovery subawards, federal fiscal years {a} to {b} (obligated)', { a: y.cdbgdr[0], b: y.cdbgdr[1] }),
    () => C.T('FEMA Public Assistance, projects that name the municipio (obligated)'),
    (y) => C.T('Federal awards of every type, federal fiscal year {y} (obligated)', { y: y.fed[1] }),
  ];
  const SHORT = ['Capital plan', 'Recovery subawards', 'FEMA Public Assistance', 'Federal awards'];

  /** A pick ('rd-5', 'sd-2') → the district's record and its kind, or null. Exported for the tests. */
  function find(d, v) {
    const m = /^(r|s)d-(\d{1,2})$/.exec(v || '');
    if (!m) return null;
    const r = (m[1] === 'r' ? d.house : d.senate).find((x) => x.n === +m[2]);
    return r ? { r, kind: m[1] === 'r' ? 'h' : 's' } : null;
  }
  /** The share of a district's figure that comes from municipios split between districts (0 to 1), or null for no money. */
  const est = (r, i) => (r.v[i] ? 1 - r.exact[i] / r.v[i] : null);
  const per = (v, p) => (p ? v / p : 0);

  function start(ctx) {
    C = ctx;
    C.fetchJson('data/spending_district.json').then((d) => { D = d; frame(); show(ctx.pd || ''); if (ctx.pd) C.$('#district').scrollIntoView(); }, (e) => {
      C.$('#psDist').innerHTML = `<p class="ps-p">${C.esc(C.T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message }))}</p>`;
    });
  }

  function name(x, kind) { return kind === 'h' ? C.T('Representative district {n}', { n: x.n }) : C.T('Senatorial district {r} ({name})', { r: x.roman, name: x.name }); }

  function frame() {
    const { T, esc } = C;
    const opt = (v, t) => `<option value="${v}">${esc(t)}</option>`;
    C.$('#psDist').innerHTML = `<p class="ps-p">${esc(T('Choose a representative or senatorial district to see the public money in its municipios that this page can place, and who represents it in the Legislative Assembly, which approves the budget. The districts are those of the plan of {plan}.', { plan: D.plan_of }))}</p>` +
      `<div class="ps-controls"><label>${esc(T('District'))} <select id="psDistPick">${opt('', T('Compare the districts'))}<optgroup label="${esc(T('Senatorial districts'))}">${D.senate.map((s) => opt('sd-' + s.n, s.roman + ' ' + s.name)).join('')}</optgroup>` +
      `<optgroup label="${esc(T('Representative districts'))}">${D.house.map((h) => opt('rd-' + h.n, T('District {n}', { n: h.n }) + ' · ' + h.m.map((m) => m[1]).join(', '))).join('')}</optgroup></select></label>` +
      `<label>${esc(T('Compare by'))} <select id="psDistMeasure">${SHORT.map((s, i) => opt(i, T(s))).join('')}</select></label></div><div class="card ps-place" id="psDistBody" aria-live="polite"></div>` +
      `<p class="ps-small">${esc(T('The money is published by municipio, not by district. A municipio wholly inside a district gives it all its money; a municipio split between districts gives each district the share of its 2020 Census residents who live there. That share is an estimate: the money is not spread by residents, a project sits in one place. The four kinds of money are different stages over different years and are never added together.'))}</p>` +
      `<p class="ps-small">${esc(T('Money recorded in San Juan includes much that Commonwealth agencies there run for all of Puerto Rico, so the districts of San Juan show more than is spent in them: {fed} of federal awards and {cd} of recovery subawards name San Juan.', { fed: C.big(D.san_juan[3]), cd: C.big(D.san_juan[1]) }))}</p>`;
    const sel = C.$('#psDistPick'), ms = C.$('#psDistMeasure');
    ms.value = String(mi);
    sel.addEventListener('change', () => { show(sel.value); C.pick(sel.value || null); });
    ms.addEventListener('change', () => { mi = +ms.value; if (!sel.value) show(''); });
  }

  function show(v) {
    if (!D) return;
    const { $, T, esc, big, pct } = C, f = find(D, v), sel = $('#psDistPick');
    if (sel) sel.value = f ? v : '';
    $('#psDistMeasure').closest('label').hidden = !!f;
    $('#psDistBody').innerHTML = f ? one(f) : compare();
    $('#psDistBody').querySelectorAll('[data-pd]').forEach((b) => b.addEventListener('click', () => { show(b.dataset.pd); C.pick(b.dataset.pd); }));
  }

  /** All the districts, senatorial then representative, by one measure per resident. */
  function compare() {
    const { T, esc, big, pct } = C, y = D.years;
    const row = (x, kind) => `<tr><th scope="row"><button type="button" class="ps-linkish" data-pd="${kind === 'h' ? 'rd' : 'sd'}-${x.n}">${esc(name(x, kind))}</button></th>` +
      `<td>${esc(big(x.v[mi]))}</td><td>${esc(big(per(x.v[mi], x.pop)))}</td><td>${est(x, mi) == null ? '—' : esc(pct(100 * est(x, mi), 0))}</td></tr>`;
    const head = `<thead><tr><th scope="col">${esc(T('District'))}</th><th scope="col">${esc(T('Dollars'))}</th><th scope="col">${esc(T('Per resident'))}</th><th scope="col">${esc(T('Estimated from split municipios'))}</th></tr></thead>`;
    const by = (a) => a.slice().sort((p, q) => per(q.v[mi], q.pop) - per(p.v[mi], p.pop));
    return `<h3>${esc(LABEL[mi](y))}</h3><p class="ps-small">${esc(T('Puerto Rico: {v}, {p} per resident. Select a district for its municipios and legislators.', { v: big(D.island[mi]), p: big(per(D.island[mi], D.residents)) }))}</p>` +
      `<table class="ps-table"><caption>${esc(T('Senatorial districts'))}</caption>${head}<tbody>${by(D.senate).map((s) => row(s, 's')).join('')}</tbody></table>` +
      `<div class="ps-tablebox"><table class="ps-table"><caption>${esc(T('Representative districts'))}</caption>${head}<tbody>${by(D.house).map((h) => row(h, 'h')).join('')}</tbody></table></div>`;
  }

  /** One district: its money, its municipios, its legislators. */
  function one({ r, kind }) {
    const { T, esc, big, pct } = C, y = D.years;
    let h = `<h3>${esc(name(r, kind))}</h3><p class="ps-p">${esc(T('{p} residents (2020 Census) in {m} municipios, whole or in part.', { p: r.pop.toLocaleString(C.loc()), m: r.m.length }))}` +
      (kind === 'h' ? ' ' + esc(T('In senatorial district {r}.', { r: D.senate[r.s - 1].roman + ' ' + D.senate[r.s - 1].name })) : ' ' + esc(T('It holds representative districts {list}.', { list: r.house.join(', ') }))) + '</p>';
    h += `<table class="ps-table"><thead><tr><th scope="col">${esc(T('Money in its municipios'))}</th><th scope="col">${esc(T('Dollars'))}</th><th scope="col">${esc(T('Per resident'))}</th><th scope="col">${esc(T('Puerto Rico, per resident'))}</th><th scope="col">${esc(T('Estimated from split municipios'))}</th></tr></thead><tbody>`;
    h += LABEL.map((lab, i) => `<tr><th scope="row">${esc(lab(y))}</th><td>${esc(big(r.v[i]))}</td><td>${esc(big(per(r.v[i], r.pop)))}</td><td>${esc(big(per(D.island[i], D.residents)))}</td><td>${est(r, i) == null ? '—' : esc(pct(100 * est(r, i), 0))}</td></tr>`).join('') + '</tbody></table>';
    h += `<h4>${esc(T('Its municipios'))}</h4><table class="ps-table"><thead><tr><th scope="col">${esc(T('Municipio'))}</th><th scope="col">${esc(T('Share of its residents in the district'))}</th><th scope="col">${esc(T('Residents in the district'))}</th></tr></thead><tbody>` +
      r.m.map((m) => `<tr><th scope="row">${esc(m[1])}</th><td>${esc(pct(m[2], m[2] % 1 ? 1 : 0))}</td><td>${esc(m[3].toLocaleString(C.loc()))}</td></tr>`).join('') + '</tbody></table>';
    h += `<p class="ps-small">${esc(T('Each municipio\'s own figures are in section 9, My municipio.'))} <a href="#municipio">${esc(T('My municipio'))}</a></p>`;
    h += `<h4>${esc(kind === 'h' ? T('Representative of the district') : T('Senators of the district'))}</h4>`;
    h += r.who.length ? `<ul class="ps-p">${r.who.map(([n, url, mail]) => `<li>${esc(n)} · <a href="${esc(url)}" target="_blank" rel="noopener">${esc(T('Official page'))}</a>${mail ? ` · <a href="mailto:${esc(mail)}">${esc(mail)}</a>` : ''}</li>`).join('')}</ul>` : `<p class="ps-small">${esc(T("Not listed on the chamber's website"))}</p>`;
    h += `<p class="ps-small">${esc(T('Also elected by all of Puerto Rico: {h} representatives and {s} senators at large (por acumulación).', { h: D.at_large.h, s: D.at_large.s }))}</p>`;
    const id = `${kind === 'h' ? 'rd' : 'sd'}-${r.n}`;
    h += `<p class="ps-p"><a href="index.html#l=districts&rg=${id}">${esc(T('See the district on the map'))}</a> · <a href="profile.html?district=${id}">${esc(T('Every dataset for the district'))}</a></p>`;
    return h;
  }

  root.PSDist = { start, show, find, est };
})(typeof window !== 'undefined' ? window : globalThis);
