/* PR Data Observatory: the "Local news" section of a municipio, December 2026 pilot (docs/municipal-news-pilot.md).
   One component for two places: the map's Place panel (compact: the overview, the topics and the five newest stories) and the area profile
   (full: every story of the selection, custom dates, named locations, "Load more" and a link to share). The selection, the grouping and the
   overview come from js/core/news.js; this file only draws them. It loads on first use, with its data (data/municipal_news_pilot.json), its
   styles (css/news.css) and its Spanish (the `news` module): the pages' first load does not carry it, and a failure here leaves the page as it was.

   Every text from the data file (headlines, outlets, place names, links) is untrusted: it goes through esc(), and a link is used only when it
   is http or https (Core.news.link). The selection lives in the address: nw= (dates), nt= (topic), nl= (location); in the hash on the map, in the
   query on the profile. The dates are publication dates in Puerto Rico; they do not follow the map's yearly timeline. */
const News = (() => {
  const C = () => Core.news, KEYS = ['nw', 'nt', 'nl'], PAGE = 10, COMPACT = 5;
  const lang = () => (I18N.lang === 'es' ? 'es' : 'en');
  const TK = (s) => s;   // a label translated where it is drawn (docs/i18n.md, rule 14)
  const TOPIC = { utilities: TK('Water and power'), mobility: TK('Roads and transport'), infrastructure: TK('Public works and buildings'), environment: TK('Environment'), hazards: TK('Hazards and weather'), economy: TK('Economy and jobs'), visitor_economy: TK('Visitor economy'), housing: TK('Housing'), health: TK('Health'), education: TK('Education'), public_money: TK('Public money') };   // the Observatory themes a story must tie to (municipal_news.py, TOPICS)
  const SIGNAL = { scheduled_event: TK('scheduled event'), hazard: TK('hazard'), opening_closing: TK('opening or closing'), investment_jobs: TK('investment or jobs'), utility_outage: TK('service outage'), public_funds: TK('public funds'), road_closure: TK('road closure'), municipal_announcement: TK('municipal announcement') };
  const KIND = { barrio: TK('barrio'), neighborhood: TK('neighborhood'), sector: TK('sector'), landmark: TK('landmark'), road: TK('road'), facility: TK('facility') };
  const LANGNAME = { es: TK('Spanish'), en: TK('English') };

  let doc = null, docP = null, cssOn = false;
  const keep = {};
  const load = () => docP || (docP = fetchJson('data/municipal_news_pilot.json').then(d => { if (!d || d.schema !== 1 || !d.stories || !d.by_municipio || !d.window) throw new Error('municipal_news_pilot.json: not the file this page reads'); return (doc = d); }).catch(e => { docP = null; throw e; }));
  const css = () => { if (cssOn) return; cssOn = true; const l = document.createElement('link'); l.rel = 'stylesheet'; l.href = 'css/news.css?v=1'; document.head.appendChild(l); };

  // ── the selection in the address ──
  const hashParts = () => location.hash.replace(/^#/, '').split('&').filter(Boolean);
  function readState(mode) {
    const p = {};
    if (mode === 'full') { const q = new URLSearchParams(location.search); KEYS.forEach(k => { p[k] = q.get(k); }); }
    else for (const part of hashParts()) { const i = part.indexOf('='), k = part.slice(0, i); if (i > 0 && KEYS.includes(k) && p[k] == null) { try { p[k] = decodeURIComponent(part.slice(i + 1)); } catch { /* a part that does not decode is no selection */ } } }
    return C().read(p);
  }
  function writeState(mode, s) {
    const w = C().write(s);
    if (mode === 'full') { const u = new URL(location.href); KEYS.forEach(k => { if (w[k]) u.searchParams.set(k, w[k]); else u.searchParams.delete(k); }); history.replaceState(null, '', u); return; }
    const parts = hashParts().filter(p => !/^(nw|nt|nl)=/.test(p));
    KEYS.forEach(k => { if (w[k]) parts.push(k + '=' + encodeURIComponent(w[k])); });
    history.replaceState(null, '', parts.length ? '#' + parts.join('&') : location.pathname + location.search);
  }

  // ── small pieces ──
  const day = (d, year) => I18N.date(d, year ? { year: 'numeric', month: 'long', day: 'numeric' } : { month: 'long', day: 'numeric' });
  const span = (a, b) => (a === b ? day(a, true) : T('{start} to {end}', { start: day(a), end: day(b, true) }));
  const through = () => I18N.date(new Date(doc.collected_through), { timeZone: 'America/Puerto_Rico', year: 'numeric', month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' });
  const ext = (u, html, cls, more) => `<a${cls ? ` class="${cls}"` : ''} href="${esc(u)}" target="_blank" rel="noopener noreferrer"${more || ''}>${html}</a>`;
  const host = (u) => { try { return new URL(u).hostname.replace(/^www\./, ''); } catch { return ''; } };
  const head = (name, mode) => `<${mode === 'full' ? 'h2' : 'h3'} class="${mode === 'full' ? 'nw-h' : 'sec nw-h'}">${esc(T('Local news'))} <span class="nw-pilot">${esc(T('December 2026 pilot'))}</span></${mode === 'full' ? 'h2' : 'h3'}>`;

  function cites(p, nums) {
    return p.cite.map(id => { const s = doc.stories[id], u = C().link(s.url), n = nums.get(id); return u ? ext(u, '[' + n + ']', 'nw-cite', ` aria-label="${esc(T('Source {n}: {outlet}', { n, outlet: s.outlet }))}" title="${esc(s.outlet + ': ' + s.title)}"`) : `<span class="nw-cite">[${n}]</span>`; }).join('');
  }

  function overviewHtml(ov, sel, key) {
    if (!ov) return '';
    const nums = C().citeNumbers(ov), n = sel.list.length;
    const basis = `<p class="nw-fine">${esc(Tn(n, 'From {n} collected headline, published {dates}. Reported by the outlets; the Observatory has not confirmed it.', 'From {n} collected headlines, published {dates}. Reported by the outlets; the Observatory has not confirmed them.', { dates: span(sel.from, sel.to) }))}</p>`;
    if (ov.kind === 'ai') {
      return `<div class="nw-ov" data-key="${esc(key)}"><div class="nw-ovh"><b class="nw-ai">${esc(T('AI-generated overview'))}</b><span>${esc(T('Based on collected headlines'))}</span></div>
        <p class="nw-ovt">${ov.sentences.map(p => esc(p.text) + ' ' + cites(p, nums)).join(' ')}</p>
        ${ov.highlights.length ? `<ul class="nw-hl">${ov.highlights.map(p => `<li>${esc(p.text)} ${cites(p, nums)}</li>`).join('')}</ul>` : ''}${basis}</div>`;
    }
    return `<div class="nw-ov" data-key="${esc(key)}"><div class="nw-ovh"><b>${esc(T('Highlights for these filters'))}</b><span>${esc(T('In the headlines\' own words; no new summary was written'))}</span></div>
      <ul class="nw-hl">${ov.highlights.map(p => `<li><span${p.lang && p.lang !== lang() ? ` lang="${p.lang}"` : ''}>${esc(p.text)}</span> ${cites(p, nums)}${p.missing ? ` <span class="nw-tag warn">${esc(T('No translation saved; original shown'))}</span>` : !p.original ? ` <span class="nw-tag mt">${esc(T('Machine translation'))}</span>` : ''}${p.outlets > 1 ? ` <span class="nw-fine">${esc(T('Carried by {n} outlets', { n: p.outlets }))}</span>` : ''}</li>`).join('')}</ul>${basis}</div>`;
  }

  function card(r, geoid, ui) {
    const s = r.s, L = lang(), h = C().headline(s, L), showOrig = ui.orig.has(r.id) && !h.original, u = C().link(s.url), id = 'nwp-' + r.id;
    const text = showOrig ? s.title : h.text, tl = showOrig ? s.lang : h.lang;
    const title = `<span${tl && tl !== L ? ` lang="${tl}"` : ''}${showOrig ? ' class="nw-orig"' : ''}>${esc(text)}</span>`;
    const loc = s.location && s.location.geoid === geoid ? s.location : null;
    const also = s.also.filter(a => C().link(a.url));
    const tags = [
      h.missing ? `<span class="nw-tag warn">${esc(T('No translation saved; original shown'))}</span>` : h.original ? '' : `<span class="nw-tag mt">${esc(showOrig ? T('Original headline') : T('Machine translation'))}</span>`,
      r.a.relation === 'affects' ? `<span class="nw-tag">${esc(T('Affects this municipio'))}</span>` : '',
      ...s.topics.map(t => `<span class="nw-tag">${esc(T(TOPIC[t] || t))}</span>`),
      loc ? `<span class="nw-tag loc">${esc(loc.name)}</span>` : '',
      ...s.signals.map(g => `<span class="nw-tag claim">${esc(T('Reported, not confirmed: {what}', { what: T(SIGNAL[g] || g) }))}</span>`),
      `<span class="nw-tag ev">${esc(T('Headline only'))}</span>`].join('');
    const srcLang = s.lang ? T(LANGNAME[s.lang]) : null;
    const pop = `<div class="nw-pop" id="${id}" role="group" aria-label="${esc(T('Source preview'))}" hidden>
      <div class="nw-src"><span class="nw-lbl">${esc(srcLang ? T('From the source · original headline, in {language}', { language: srcLang }) : T('From the source · original headline'))}</span>
        <p class="nw-srct"${s.lang ? ` lang="${s.lang}"` : ''}>${esc(s.title)}</p>
        <p class="nw-by">${esc(s.outlet)} · ${esc(T('published {date}', { date: day(s.day, true) }))}</p>
        ${u ? `<p class="nw-url">${ext(u, esc(host(u) + '/…'))} · ${esc(s.route === 'publisher' ? T('the outlet\'s own link') : T('a Google News link; the outlet\'s own address was not resolved'))}</p>` : ''}
        <p class="nw-fine">${esc(T('No excerpt is available: the pilot collected headlines only. The full article is at the publisher.'))}</p></div>
      ${h.original ? '' : `<div class="nw-tr"><span class="nw-lbl">${esc(h.missing ? T('Translation') : T('Machine translation (AI)'))}</span><p>${esc(h.missing ? T('No translation is saved for this headline.') : h.text)}</p></div>`}
      <div class="nw-popact">${u ? ext(u, esc(T('Read original article')) + ' <span aria-hidden="true">↗</span>', 'btn primary') : ''}<button type="button" class="linklike" data-nw="close">${esc(T('Close preview'))}</button></div>
      <p class="nw-fine">${esc(T('The link opens the publisher\'s page in its own language.'))}</p></div>`;
    return `<li class="nw-card" data-id="${r.id}">
      <div class="nw-t">${u ? ext(u, title, 'nw-link') : title}</div>
      <div class="nw-by">${esc(s.outlet)} · ${esc(day(s.day, true))}${also.length ? ` · ${esc(T('Also carried by'))} ${also.map(a => ext(a.url, esc(a.outlet))).join(', ')}` : ''}</div>
      <div class="nw-tags">${tags}</div>
      <div class="nw-act"><button type="button" class="linklike" data-nw="preview" aria-expanded="false" aria-controls="${id}">${esc(T('Preview source'))}</button>${h.original || h.missing ? '' : `<button type="button" class="linklike" data-nw="orig" aria-pressed="${showOrig}">${esc(showOrig ? T('View translation') : T('View original'))}</button>`}</div>
      ${pop}</li>`;
  }

  // when each source last worked, from the collector's status file (municipal_news.py, feed)
  const sourceStatus = () => {
    const S = doc.source_status; if (!S || !S.sources || !S.sources.length) return '';
    const when = I18N.date(new Date(S.updated), { timeZone: 'America/Puerto_Rico', year: 'numeric', month: 'long', day: 'numeric', hour: 'numeric', minute: '2-digit' });
    const names = f => S.sources.filter(f).map(x => x.source).join(', '), part = names(x => x.ok && x.partial), down = names(x => !x.ok);
    return `<p>${esc(T('The collector last read its sources on {when} (Puerto Rico time). Sources that answered: {ok} of {all}.', { when, ok: S.sources.filter(x => x.ok).length, all: S.sources.length }))}${part ? ' ' + esc(T('{names} answered only in part on that run, so headlines for some municipios may be missing.', { names: part })) : ''}${down ? ' ' + esc(T('Did not answer on that run: {names}.', { names: down })) : ''}</p>`;
  };
  const about = () => `<details class="nw-about"><summary>${esc(T('About this coverage'))}</summary>
    <p>${esc(T('This is a pilot. It holds headlines published from {dates}, collected through {when} (Puerto Rico time). It is not a live feed and not a complete record of the month: nothing published after that time is in it, and a day the collector did not run can be missing headlines.', { dates: span(doc.window.start, doc.window.end), when: through() }))}</p>
    ${sourceStatus()}
    <p>${esc(T('A fixed rule matched each headline to a municipio. An AI review then kept the headlines that say the story happened in the municipio or affects it. Neither step confirms what the outlets reported.'))}</p>
    <p>${esc(T('Only headlines, outlets, dates and links were collected. No article was read, so the overview and the translations rest on headlines alone.'))}</p>
    <p>${esc(T('Only stories that tie to what the Observatory maps or measures are shown: water and power, roads and transport, public works, the environment, hazards, the economy, housing, health, education and public money. Festivals, celebrations, court cases and personal stories are left out.'))}</p>
    <p>${esc(T('Crime reports and the deaths or injuries of private individuals are left out. Sports results are left out too.'))}</p>
    <p>${esc(T('The investment announcements come from a separate search of 2026 headlines that name Puerto Rico. Keyword rules read the amount and the jobs from each headline, and an AI review removed totals, statistics and money that goes elsewhere. They are candidates for a person to confirm.'))}</p>
    <p>${esc(T('Small municipios get little press. The number of stories does not measure a municipio.'))}</p>
    <p>${esc(T('Changing the Observatory\'s language changes what is shown here. It does not translate the publisher\'s page.'))}</p></details>`;

  // ── investment announcements: candidates read from headlines, for the whole of 2026 so far (docs/municipal-news-pilot.md) ──
  const INV_COMPACT = 3;
  const n0 = (v) => Number(v).toLocaleString(lang() === 'es' ? 'es-PR' : 'en-US');
  function invRow(r) {
    const also = (r.also || []).filter(a => C().link(a.url)), more = r.outlets - 1 - also.length;
    const tags = [
      r.amount_text.length ? `<span class="nw-tag claim">${esc(T('Amount in the headline: {amount}', { amount: r.amount_text.join(' / ') }))}</span>` : `<span class="nw-tag">${esc(T('No amount in the headline'))}</span>`,
      r.jobs.length ? `<span class="nw-tag claim">${esc(T('Jobs in the headline: {jobs}', { jobs: r.jobs.map(j => n0(j)).join(' / ') }))}</span>` : '',
      `<span class="nw-tag">${esc(r.kind === 'public_funds' ? T('Public funds') : T('Company or private'))}</span>`,
      r.outside ? `<span class="nw-tag warn">${esc(T('The amount may cover places outside Puerto Rico'))}</span>` : '',
      r.amounts_differ ? `<span class="nw-tag warn">${esc(T('Outlets report different amounts'))}</span>` : '',
      `<span class="nw-tag ev">${esc(T('Headline only'))}</span>`].join('');
    return `<li class="nw-card nw-invc"><div class="nw-t">${ext(r.url, `<span>${esc(r.title)}</span>`, 'nw-invlink')}</div>
      <div class="nw-by">${esc(r.outlet)} · ${esc(day(r.day, true))}${also.length ? ` · ${esc(T('Also carried by'))} ${also.map(a => ext(a.url, esc(a.outlet))).join(', ')}${more > 0 ? ' ' + esc(Tn(more, 'and {n} more outlet', 'and {n} more outlets')) : ''}` : ''}</div>
      <div class="nw-tags">${tags}</div></li>`;
  }
  function investmentsHtml(geoid, name, mode) {
    const inv = C().investments(doc, geoid);
    if (!inv) return '';
    const full = mode === 'full', here = full ? inv.here : inv.here.slice(0, INV_COMPACT), H = full ? 'h3' : 'h4';
    return `<div class="nw-inv"><${H} class="nw-invh">${esc(T('Investment announcements'))} <span class="nw-pilot">${esc(T('Candidates, not confirmed'))}</span></${H}>
      <p class="nw-fine">${esc(T('Read from headlines published {dates}. Each row is what a headline says. No one has confirmed the company, the amount or the share that is for Puerto Rico, and the amounts are not added up.', { dates: span(inv.window.start, inv.window.end) }))}</p>
      ${inv.here.length ? `<p class="nw-count">${esc(Tn(inv.here.length, '{n} announcement names {name}', '{n} announcements name {name}', { name }))}</p><ol class="nw-list">${here.map(invRow).join('')}</ol>`
        : `<p class="nw-status">${esc(T('No collected headline names {name} in an investment announcement.', { name }))}</p><p class="nw-fine">${esc(T('This does not mean no one invested here. Many announcements name Puerto Rico and no municipio.'))}</p>`}
      ${full ? (inv.island.length ? `<details class="nw-about nw-invi"><summary>${esc(Tn(inv.island.length, '{n} announcement for Puerto Rico names no municipio', '{n} announcements for Puerto Rico name no municipio'))}</summary><p class="nw-fine">${esc(T('These are not counted for any municipio. The headline does not say where the money goes.'))}</p><ol class="nw-list">${inv.island.map(invRow).join('')}</ol></details>` : '')
        : `<p class="nw-all"><a href="${esc(C().profileHref(geoid, C().read({})))}">${esc(T('All investment announcements, with those that name no municipio ({n})', { n: n0(inv.here.length + inv.island.length) }))}</a></p>`}
      <p class="nw-fine">${esc(T('Earlier months hold fewer headlines because the search returns fewer old stories. A month with few rows was not a slower month.'))}</p></div>`;
  }

  // ── drawing ──
  function draw(el, geoid, name, mode, ui) {
    let s = readState(mode), sel = C().select(doc, geoid, s);
    if (s.loc && !sel.locs.some(l => C().norm(l.name) === C().norm(s.loc))) { s.loc = null; writeState(mode, s); sel = C().select(doc, geoid, s); }   // a location belongs to one municipio: it does not follow the reader to the next
    if (s.topic && !sel.topics.some(t => t[0] === s.topic)) { s.topic = null; writeState(mode, s); sel = C().select(doc, geoid, s); }   // a topic with no story in these dates has no chip to turn it off: it is dropped
    const L = lang();
    const ov = C().overview(doc, geoid, s, L, sel), key = C().key(doc, geoid, s, L, sel.list.map(r => r.id));
    const full = mode === 'full', shown = sel.list.slice(0, full ? ui.shown : COMPACT), W = doc.window;
    const preset = (w, label) => `<button type="button" class="chip nw-chip" data-nw="w" data-v="${w}" data-k="w-${w}" aria-pressed="${s.w === w}">${esc(label)}</button>`;
    const filtered = !!(sel.topic || s.loc);
    const emptyNote = `<p class="nw-status">${esc(T('No matching coverage in this collection.'))}</p><p class="nw-fine">${esc(T('This does not mean nothing happened. The pilot holds headlines from {dates} only, and small municipios get little press.', { dates: span(W.start, W.end) }))}</p>`;
    el.innerHTML = `<section class="nw ${full ? 'nw-full' : 'nw-compact'}" aria-label="${esc(T('Local news for {name}', { name }))}">
      ${head(name, mode)}
      <p class="nw-meta"><b>${esc(name)}</b> · ${esc(T('news dates: {dates}', { dates: span(sel.from, sel.to) }))} · ${esc(T('Collected through {when} (Puerto Rico time)', { when: through() }))}</p>
      <div class="nw-row" role="group" aria-label="${esc(T('News dates'))}">${preset('all', T('All: {dates}', { dates: span(W.start, W.end) }))}${preset('last14', T('Last 14 days of the pilot'))}${preset('last7', T('Last 7 days of the pilot'))}${s.w === 'custom' ? `<span class="chip nw-chip on" aria-current="true">${esc(span(s.from, s.to))}</span>` : ''}</div>
      ${full ? `<form class="nw-dates" data-nw="dates" novalidate><label>${esc(T('Start date'))} <input type="date" name="from" min="${W.start}" max="${W.end}" value="${sel.from}"></label><label>${esc(T('End date'))} <input type="date" name="to" min="${W.start}" max="${W.end}" value="${sel.to}"></label><button type="submit" class="btn" data-k="apply">${esc(T('Apply dates'))}</button><span class="nw-err" role="alert"></span></form>` : ''}
      ${sel.total === 0 ? emptyNote : `
      <div class="nw-live" aria-live="polite">${overviewHtml(ov, sel, key)}</div>
      ${sel.topics.length ? `<div class="nw-row" role="group" aria-label="${esc(T('Topics'))}">${sel.topics.map(([t, n]) => `<button type="button" class="chip nw-chip" data-nw="topic" data-v="${t}" data-k="t-${t}" aria-pressed="${sel.topic === t}">${esc(T(TOPIC[t] || t))} <b>${n}</b></button>`).join('')}</div>` : ''}
      ${sel.locs.length ? `<div class="nw-row" role="group" aria-label="${esc(T('Named locations'))}"><span class="nw-rowl">${esc(T('Places the headlines name:'))}</span>${sel.locs.map((l, i) => `<button type="button" class="chip nw-chip loc" data-nw="loc" data-v="${esc(l.name)}" data-k="l-${i}" aria-pressed="${!!s.loc && C().norm(s.loc) === C().norm(l.name)}" title="${esc(T(KIND[l.kind] || l.kind))}">${esc(l.name)} <b>${l.n}</b></button>`).join('')}</div>` : ''}
      ${sel.list.length ? `<p class="nw-count" role="status">${esc(Tn(sel.list.length, 'Showing {shown} of {n} story, newest first', 'Showing {shown} of {n} stories, newest first', { shown: shown.length }))}${filtered ? ` · <button type="button" class="linklike" data-nw="clear" data-k="clear">${esc(T('Clear filters'))}</button>` : ''}</p>
      <ol class="nw-list">${shown.map(r => card(r, geoid, ui)).join('')}</ol>` : emptyNote + (filtered ? `<p><button type="button" class="linklike" data-nw="clear" data-k="clear">${esc(T('Clear filters'))}</button></p>` : '')}
      ${full ? `<div class="nw-foot">${shown.length < sel.list.length ? `<button type="button" class="btn" data-nw="more" data-k="more">${esc(T('Load more'))}</button>` : ''}<button type="button" class="btn" data-nw="copy" data-k="copy">${esc(T('Copy link to this selection'))}</button><span class="nw-copied" role="status"></span></div>`
        : sel.list.length ? `<p class="nw-all"><a href="${esc(C().profileHref(geoid, s))}">${esc(Tn(sel.list.length, 'All local news for {name} ({n} story)', 'All local news for {name} ({n} stories)', { name }))}</a></p>` : ''}`}
      ${investmentsHtml(geoid, name, mode)}
      ${about()}
    </section>`;
  }

  /** Draw again after a change, and put the keyboard focus back on the control that was used. */
  function redraw(el, ctx) {
    const k = document.activeElement && el.contains(document.activeElement) ? document.activeElement.dataset.k : null;
    draw(el, ctx.geoid, ctx.name, ctx.mode, ctx.ui);
    if (k) { const again = el.querySelector(`[data-k="${k}"]`); if (again) again.focus(); }
  }

  // ── the source preview: hover and keyboard focus on a fine pointer, the Preview button everywhere ──
  const fine = () => matchMedia('(hover: hover) and (pointer: fine)').matches;
  function preview(el) {
    let open = null, by = null, tOpen = 0, tClose = 0;
    const close = (refocus) => { clearTimeout(tOpen); clearTimeout(tClose); if (!open) return; const c = open, b = c.querySelector('[data-nw="preview"]'), inside = c.querySelector('.nw-pop').contains(document.activeElement); c.querySelector('.nw-pop').hidden = true; c.classList.remove('nw-float'); b.setAttribute('aria-expanded', 'false'); open = by = null; if (refocus || inside) b.focus(); };
    const show = (c, how) => { if (open && open !== c) close(); clearTimeout(tClose); c.querySelector('.nw-pop').hidden = false; c.classList.toggle('nw-float', how !== 'button'); c.querySelector('[data-nw="preview"]').setAttribute('aria-expanded', 'true'); open = c; by = how; };
    const cardOf = (t) => (t && t.closest ? t.closest('.nw-card') : null);
    el.addEventListener('mouseover', (e) => { if (!fine()) return; const c = cardOf(e.target); if (c && c === open) clearTimeout(tClose); if (c && c !== open && e.target.closest('.nw-link')) { clearTimeout(tOpen); tOpen = setTimeout(() => show(c, 'hover'), 350); } });
    el.addEventListener('mouseout', (e) => { const c = cardOf(e.target); if (!c || c.contains(e.relatedTarget)) return; clearTimeout(tOpen); if (c === open && by === 'hover') tClose = setTimeout(() => close(), 300); });
    el.addEventListener('focusin', (e) => { if (!fine()) return; const a = e.target.closest && e.target.closest('.nw-link'); if (a && a.matches(':focus-visible') && cardOf(a) !== open) show(cardOf(a), 'focus'); });
    el.addEventListener('focusout', (e) => { const c = cardOf(e.target); if (c && c === open && by !== 'button' && !c.contains(e.relatedTarget)) close(); });
    el.addEventListener('keydown', (e) => { if (e.key === 'Escape' && open) { e.stopPropagation(); close(true); } });
    return { toggle: (c) => (open === c && by === 'button' ? close(true) : show(c, 'button')), close };
  }

  function wire(el, ctx) {
    if (el.dataset.nwWired) return;
    el.dataset.nwWired = '1';
    const pv = preview(el), mode = ctx.mode;
    const set = (change) => { const s = readState(mode); change(s); writeState(mode, s); ctx.ui.shown = PAGE; pv.close(); redraw(el, ctx); };
    el.addEventListener('click', (e) => {
      const b = e.target.closest('[data-nw]'); if (!b || !el.contains(b) || b.tagName === 'FORM') return;
      const a = b.dataset.nw, v = b.dataset.v;
      if (a === 'w') set(s => { s.w = v; s.from = s.to = null; });
      else if (a === 'topic') set(s => { s.topic = s.topic === v ? null : v; });
      else if (a === 'loc') set(s => { s.loc = s.loc && C().norm(s.loc) === C().norm(v) ? null : v; });
      else if (a === 'clear') set(s => { s.topic = s.loc = null; });
      else if (a === 'more') { ctx.ui.shown += PAGE; redraw(el, ctx); }
      else if (a === 'orig') { const id = b.closest('.nw-card').dataset.id; ctx.ui.orig.has(id) ? ctx.ui.orig.delete(id) : ctx.ui.orig.add(id); pv.close(); draw(el, ctx.geoid, ctx.name, mode, ctx.ui); const again = el.querySelector(`.nw-card[data-id="${id}"] [data-nw="orig"]`); if (again) again.focus(); }
      else if (a === 'preview') pv.toggle(b.closest('.nw-card'));
      else if (a === 'close') pv.close(true);
      else if (a === 'copy') { const say = (t) => { const o = el.querySelector('.nw-copied'); if (o) o.textContent = t; }; (navigator.clipboard ? navigator.clipboard.writeText(location.href) : Promise.reject()).then(() => say(T('Link copied')), () => say(T('Copy the address from the browser\'s address bar.'))); }
      else if (a === 'retry') panel(el, ctx.geoid, ctx.name, { mode });
    });
    el.addEventListener('submit', (e) => {
      const f = e.target.closest('[data-nw="dates"]'); if (!f) return;
      e.preventDefault();
      const from = f.elements.from.value, to = f.elements.to.value, W = doc.window;
      if (!C().validDay(from) || !C().validDay(to) || from > to || to < W.start || from > W.end) { f.querySelector('.nw-err').textContent = T('Choose a start date and an end date within {dates}, with the start first.', { dates: span(W.start, W.end) }); return; }
      set(s => { s.w = 'custom'; s.from = from < W.start ? W.start : from; s.to = to > W.end ? W.end : to; });
    });
  }

  /** Draw the section for a municipio in `el`. mode 'compact' (the map's panel) or 'full' (the profile). Safe to call again and again: while the
   *  data loads the section says so under the new name, and an answer that arrives for a municipio the element no longer shows is dropped. */
  function panel(el, geoid, name, o = {}) {
    if (!el) return Promise.resolve();
    const mode = o.mode === 'full' ? 'full' : 'compact';
    css();
    const ctx = el.nwCtx || (el.nwCtx = keep[mode] && keep[mode].geoid === geoid ? keep[mode] : { mode, ui: { shown: PAGE, orig: new Set() } });   // the map draws its panel again on every filter change: the same municipio keeps what the reader opened
    keep[mode] = ctx;
    if (ctx.geoid !== geoid) ctx.ui = { shown: PAGE, orig: new Set() };
    ctx.geoid = geoid; ctx.name = name;
    wire(el, ctx);
    if (!doc) el.innerHTML = `<section class="nw">${head(name, mode)}<p class="nw-status" role="status">${esc(T('Loading local news for {name}…', { name }))}</p></section>`;
    return load().then(() => { if (el.isConnected && el.nwCtx === ctx && ctx.geoid === geoid) draw(el, geoid, name, mode, ctx.ui); },
      () => { if (el.isConnected && el.nwCtx === ctx && ctx.geoid === geoid) el.innerHTML = `<section class="nw">${head(name, mode)}<p class="nw-status" role="alert">${esc(T('The local news could not be loaded. The rest of this page is not affected.'))} <button type="button" class="linklike" data-nw="retry">${esc(T('Try again'))}</button></p></section>`; });
  }

  return { panel, readState, writeState };
})();
