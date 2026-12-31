/* PR Data Observatory core: the municipal news pilot, December 1 to 23, 2026 (docs/municipal-news-pilot.md).

   One selection, used by the map's Place panel and the area profile (js/news.js draws both): the stories of one municipio inside a window of
   publication dates, by topic and by named location, newest first; the developments several stories report; and the overview of that selection.

   The file it reads, data/municipal_news_pilot.json (municipal_news.py), holds headlines, outlets, dates and links. No article text. A story is
   listed under a municipio only when a review decision says it occurred there or affects it. Nothing here confirms the reporting.

   The dates are publication dates in Puerto Rico (the file's "day"), and the window is closed at both ends. They have nothing to do with the
   map's yearly timeline.

   The overview is never borrowed from a wider selection: a saved AI overview is used only when its evidence is exactly the stories selected
   (a whole window, no topic, no location). Any other selection gets highlights built from those stories' own headlines, each with its source. */
(function (root, factory) {
  const api = factory();
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core.news = api; }
})(typeof self !== 'undefined' ? self : this, function () {
  const has = (o, k) => o != null && Object.prototype.hasOwnProperty.call(o, k);
  const DAY = /^(\d{4})-(\d{2})-(\d{2})$/;
  /** A real calendar day written yyyy-mm-dd. */
  const validDay = (s) => { const m = DAY.exec(s || ''); if (!m) return false; const d = new Date(Date.UTC(+m[1], +m[2] - 1, +m[3])); return d.getUTCMonth() === +m[2] - 1 && d.getUTCDate() === +m[3]; };
  const PRESETS = ['all', 'last14', 'last7'];

  /** The selection an address asks for: { w: a preset or 'custom', from, to, topic, loc }. What does not read is the default, never an error. */
  function read(p) {
    const s = { w: 'all', from: null, to: null, topic: null, loc: null }, nw = String((p && p.nw) || '');
    if (PRESETS.includes(nw)) s.w = nw;
    else { const m = /^(\d{4}-\d{2}-\d{2})_(\d{4}-\d{2}-\d{2})$/.exec(nw); if (m && validDay(m[1]) && validDay(m[2]) && m[1] <= m[2]) { s.w = 'custom'; s.from = m[1]; s.to = m[2]; } }
    const nt = String((p && p.nt) || ''); if (/^[a-z_]{1,40}$/.test(nt)) s.topic = nt;
    const nl = String((p && p.nl) || '').trim(); if (nl && nl.length <= 80) s.loc = nl;
    return s;
  }
  /** The address parts of a selection: null for a part at its default. */
  const write = (s) => ({ nw: s.w === 'custom' ? s.from + '_' + s.to : s.w === 'all' ? null : s.w, nt: s.topic || null, nl: s.loc || null });

  /** The window of a selection, cut to the pilot's own: [from, to], both included. */
  function range(doc, s) {
    const W = doc.window;
    if (s.w === 'custom') return [s.from < W.start ? W.start : s.from, s.to > W.end ? W.end : s.to];
    return has(doc.presets, s.w) ? doc.presets[s.w].slice() : [W.start, W.end];
  }

  const norm = (t) => String(t || '').normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();

  /** The stories of a municipio for a selection.
   *  dated: inside the window, before topic and location (the chips count these); list: after them, newest first. Each row: { id, s: the story, a: its association }. */
  function select(doc, geoid, s) {
    const [from, to] = range(doc, s), assoc = has(doc.by_municipio, geoid) ? doc.by_municipio[geoid] : [];
    const rows = assoc.filter(a => has(doc.stories, a.id)).map(a => ({ id: a.id, s: doc.stories[a.id], a }));
    const dated = rows.filter(r => r.s.day >= from && r.s.day <= to);
    const here = (r) => (r.s.location && r.s.location.geoid === geoid ? r.s.location : null);
    const topic = s.topic && doc.topics.includes(s.topic) ? s.topic : null, loc = s.loc ? norm(s.loc) : null;
    const list = dated.filter(r => (!topic || r.s.topics.includes(topic)) && (!loc || (here(r) && norm(here(r).name) === loc)));
    list.sort((x, y) => (x.s.published < y.s.published ? 1 : x.s.published > y.s.published ? -1 : x.id < y.id ? -1 : 1));
    const topics = doc.topics.map(t => [t, dated.filter(r => r.s.topics.includes(t)).length]).filter(x => x[1]);
    const locs = new Map(); dated.forEach(r => { const l = here(r); if (l) { const k = norm(l.name), e = locs.get(k) || { name: l.name, kind: l.kind, n: 0 }; e.n++; locs.set(k, e); } });
    return { from, to, total: rows.length, dated, list, topic, topics, locs: [...locs.values()].sort((a, b) => b.n - a.n || a.name.localeCompare(b.name)), here };
  }

  /** The developments of a list: stories a review grouped as one development are one item; every other story is its own. Order of the list kept.
   *  outlets: every outlet that carried it, once. Several outlets repeat one report; they are not independent confirmation. */
  function developments(list) {
    const by = new Map(), out = [];
    for (const r of list) {
      const k = r.s.development;
      let g = k ? by.get(k) : null;
      if (!g) { g = { rows: [], outlets: [] }; out.push(g); if (k) by.set(k, g); }
      g.rows.push(r);
      for (const o of [r.s.outlet, ...r.s.also.map(a => a.outlet)]) if (o && !g.outlets.includes(o)) g.outlets.push(o);
    }
    return out;
  }

  /** A story's headline for a reader of `lang`: the original when it is in that language, else its saved translation, else the original, marked missing. */
  function headline(s, lang) {
    if (s.lang === lang) return { text: s.title, lang, original: true, missing: false };
    const tr = s.title_tr && s.title_tr[lang];
    return tr ? { text: tr, lang, original: false, missing: false } : { text: s.title, lang: s.lang || null, original: true, missing: true };
  }

  const sameSet = (a, b) => a.length === b.length && a.every(x => b.includes(x));

  /** The overview of a selection, or null when it holds no story.
   *  kind 'ai': a saved AI overview whose evidence is exactly this selection. kind 'highlights': up to three developments of the selection, in their
   *  headlines' words (the widest carried first, then the newest), each citing its stories. */
  function overview(doc, geoid, s, lang, sel) {
    const ids = sel.list.map(r => r.id);
    if (!ids.length) return null;
    const saved = !sel.topic && !s.loc && s.w !== 'custom' && has(doc.overviews, geoid) && has(doc.overviews[geoid], s.w) ? doc.overviews[geoid][s.w] : null;
    if (saved && sameSet(saved.evidence, ids) && has(saved, lang)) {
      const parts = saved[lang], ok = (p) => p.cite.length && p.cite.every(c => ids.includes(c));
      if (parts.sentences.length && parts.sentences.every(ok) && (parts.highlights || []).every(ok)) return { kind: 'ai', sentences: parts.sentences, highlights: parts.highlights || [], evidence: ids };
    }
    const devs = developments(sel.list).map((g, i) => ({ g, i })).sort((a, b) => b.g.outlets.length - a.g.outlets.length || a.i - b.i).slice(0, 3).sort((a, b) => a.i - b.i);
    return { kind: 'highlights', sentences: [], evidence: ids, highlights: devs.map(({ g }) => { const h = headline(g.rows[0].s, lang); return { text: h.text, lang: h.lang, missing: h.missing, original: h.original, cite: g.rows.map(r => r.id), outlets: g.outlets.length }; }) };
  }

  /** The number each cited story gets, in the order the overview first cites it. */
  function citeNumbers(ov) {
    const n = new Map();
    if (ov) for (const p of [...ov.sentences, ...ov.highlights]) for (const c of p.cite) if (!n.has(c)) n.set(c, n.size + 1);
    return n;
  }

  /** What an overview was made for: the generation, the municipio, the language, the selection and its stories. Two selections never share a key. */
  const key = (doc, geoid, s, lang, ids) => [(doc.generation && doc.generation.version) || '', geoid, lang, s.w, s.from || '', s.to || '', s.topic || '', norm(s.loc), ids.slice().sort().join('.')].join('|');

  /** A link that may go in href: http or https only. */
  const link = (u) => (typeof u === 'string' && /^https?:\/\/[^\s<>"']+$/.test(u) ? u : null);

  /** The profile's address for a municipio and a selection. */
  function profileHref(geoid, s) {
    const w = write(s), q = ['area=' + encodeURIComponent(geoid)];
    for (const k of ['nw', 'nt', 'nl']) if (w[k]) q.push(k + '=' + encodeURIComponent(w[k]));
    return 'profile.html?' + q.join('&') + '#news';
  }

  /** The candidate investment announcements for a municipio, newest first, or null when the file holds none.
   *  here: the announcements whose headlines name the municipio; island: those that name no municipio at all. An announcement that names another
   *  municipio is in neither list. Each is a headline's claim: nothing here adds amounts up or confirms one. */
  function investments(doc, geoid) {
    const I = doc && doc.investments;
    if (!I || !Array.isArray(I.records) || !I.window) return null;
    const ok = I.records.filter(r => r && r.status === 'candidate' && validDay(r.day) && Array.isArray(r.geoids) && link(r.url));
    return { window: I.window, total: ok.length, here: ok.filter(r => r.geoids.includes(geoid)), island: ok.filter(r => !r.geoids.length) };
  }

  return { PRESETS, validDay, read, write, range, select, developments, headline, overview, citeNumbers, key, link, profileHref, norm, investments };
});
