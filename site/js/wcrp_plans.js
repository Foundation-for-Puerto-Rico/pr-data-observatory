/* What the plans say about a WCRP community (plans.py, plan_items.json; docs/plans.md): the actions of the community's own plan,
   the items of other plans that name it or fall in a barrio its outline covers, and the count of its municipio's hazard
   mitigation plan. app.js loads this file with plan_items.json the first time a WCRP community is clicked (wcrpPopupEl),
   so the map's startup scripts stay inside their budget (routes.json, docs/performance.md). Uses app.js's esc, T and I18N. */
const PLAN_SHOWN = 6;   // actions listed before "all actions"
function planItemLi(r, doc, note) {
  const title = I18N.lang === 'es' ? r.title_es : r.title_en;
  const st = (doc.vocab.statuses[r.status] || {})[I18N.lang] || r.status;
  const cost = r.cost_as_stated ? ` · ${esc(r.cost_as_stated.length > 60 ? r.cost_as_stated.slice(0, 58) + '…' : r.cost_as_stated)}` : '';
  return `<li><a href="${esc(r.source)}" target="_blank" rel="noopener">${esc(title)}</a><span class="meta"> ${esc(st)}${cost} · ${esc(T('p. {n}', { n: r.page }))}${note ? ` · ${esc(note)}` : ''}</span></li>`;
}
function wcrpPlansHtml(list, doc) {
  const plans = Object.fromEntries(doc.plans.map(p => [p.id, p]));
  const pname = p => (p.short || {})[I18N.lang] || p.title;
  let html = `<h5>${esc(T('What the plans say'))}</h5>`;
  for (const c of list) {
    const about = doc.items.filter(r => (r.wcrp || []).includes(c.comunidad));
    const own = about.filter(r => r.wcrp_basis[r.wcrp.indexOf(c.comunidad)] === 'plan').sort((a, b) => a.page - b.page);
    const other = about.filter(r => r.wcrp_basis[r.wcrp.indexOf(c.comunidad)] !== 'plan');
    if (list.length > 1) html += `<div class="meta"><b>${esc(c.comunidad)}</b></div>`;
    if (own.length) {
      const p = plans[own[0].plan], first = own.filter(r => r.status === 'prioritized');
      const shown = (first.length ? first : own).slice(0, PLAN_SHOWN);
      html += `<div class="meta">${esc(T('Community resilience plan: {n} actions, {m} of them prioritized by the community', { n: own.length, m: first.length }))} · <a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(T('plan (PDF)'))}</a></div>`
        + `<ul class="plan-acts-list">${shown.map(r => planItemLi(r, doc)).join('')}</ul>`
        + (own.length > shown.length ? `<details><summary>${esc(T('All {n} actions', { n: own.length }))}</summary><ul class="plan-acts-list">${own.filter(r => !shown.includes(r)).map(r => planItemLi(r, doc)).join('')}</ul></details>` : '');
    } else if (c.estado === 'plan_aprobado') {
      html += `<div class="meta">${esc(T("The actions of this community's plan are not on the map yet."))}</div>`;
    }
    if (other.length) html += `<div class="meta">${esc(T('In other plans'))}</div><ul class="plan-acts-list">${other.map(r => planItemLi(r, doc,
      r.wcrp_basis[r.wcrp.indexOf(c.comunidad)] === 'name' ? T('{plan}: names a place with this name', { plan: pname(plans[r.plan]) }) : T('{plan}: in a barrio this community covers', { plan: pname(plans[r.plan]) }))).join('')}</ul>`;
    // the municipio's hazard mitigation plan, by its count: its actions are for the whole municipio
    const hmp = doc.plans.filter(p => p.kind === 'hazard_mitigation' && (p.covers.geoids || []).includes(c.geoid));
    html += hmp.length ? hmp.map(p => `<div class="meta">${esc(T('{plan}: {n} actions for the municipio', { plan: pname(p), n: p.items }))} · <a href="${esc(p.url)}" target="_blank" rel="noopener">${esc(T('plan (PDF)'))}</a></div>`).join('')
      : `<div class="meta">${esc(T("{muni}'s hazard mitigation plan is not on the map yet.", { muni: c.municipio }))}</div>`;
  }
  return html + `<div class="src">${esc(T('Drafted with AI assistance from each plan and checked by a program against its page; not yet reviewed by a person. An action is what the plan proposed, not a record of what was done.'))}</div>`;
}
