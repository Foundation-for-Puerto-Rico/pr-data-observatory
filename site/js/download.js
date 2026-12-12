/* PR Data Observatory: the one way a page saves a file for the visitor (docs/governance.md, rule 4.1; data governance plan, step 2).
   A page calls saveFile(o) (js/common.js), which loads this file on the first save and calls Download.save(o). The file that is saved carries
   the sources of its data, the license or terms and the credit line of each, and the date and address of the download:

     name   the name of the file
     rows   a table (an array of rows) saved as CSV: the block comes after the table, one row for each source
     text   a CSV already written in a format that takes "#" lines (the model files the map reads back): the block is written as "#" lines
     data   an object saved as JSON or GeoJSON: the block is its member "credits"
     blob   a file made elsewhere that carries its own credit line (the map image draws the map's sources): saved as it is
     from   where the data come from: names of published files ('inflation.json') and ids of sources ('acs5', or the ids a series file uses)
     note   a sentence of the page about these figures (optional)
     own    true for the visitor's own work (a saved map, a scenario, areas they drew): there is no source to credit and the file is saved as it is

   The sources come from data/credits.json (governance.py credits(): sources.json and datasets.json), read on the first save. When that file
   cannot be read the file is still saved, and its block points to the data dictionary. tests/download.test.js checks that every file a script of
   the site saves goes through here and says where its data come from. */
const Download = (() => {
  const FALLBACK = { sources: 'Sources of the data', licence: 'License or terms', credit: 'Credit line', url: 'License address', from: 'Downloaded from the PR Data Observatory', none: 'The sources of these data and their licenses are listed in the data dictionary', note: 'Note' };
  const NUMBER = /^[+-]?(\d[\d,]*\.?\d*|\.\d+)([eE][+-]?\d+)?%?$/;
  let got = null;
  const credits = () => got || (got = fetchJson('data/credits.json').catch(() => { got = null; return null; }));

  /** One cell of a CSV. A text that a spreadsheet would run as a formula (it starts with = + - @, a tab or a return) gets an apostrophe in front; a number, or a text that is only a number, does not. */
  function cell(v) {
    if (v == null) return '';
    let s = String(v);
    if (typeof v !== 'number' && /^[=+\-@\t\r]/.test(s) && !NUMBER.test(s)) s = "'" + s;
    return /[",\r\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
  }
  const csv = (rows) => rows.map(r => r.map(cell).join(',')).join('\n');

  /** The sources behind `from`, each once, in the order given. A name of a published file stands for the sources of its record; an id the series files use stands for its record in the register, or for the group of sources credits.json gives it. */
  function sources(C, from) {
    const out = [], seen = new Set();
    const add = (id) => { const k = C.sources[id] ? id : C.alias[id]; if (k && C.sources[k] && !seen.has(k)) { seen.add(k); out.push(Object.assign({ id: k }, C.sources[k])); } };
    (from || []).forEach(f => (C.files[f] || (C.groups || {})[f] || [f]).forEach(add));
    return out;
  }

  /** The text of the file and its type, with the block. C: data/credits.json or null; day: the date of the download; href: the address of the page. */
  function build(o, C, lang, day, href) {
    const L = (C && C.labels && (C.labels[lang] || C.labels.en)) || FALLBACK, src = C && !o.own ? sources(C, o.from) : [];
    const dict = String(href || '').replace(/[?#].*$/, '').replace(/[^/]*$/, '') + 'dictionary.html';
    if (o.rows) {
      const table = o.own ? [] : [[], ...(src.length ? [[L.sources, L.licence, L.credit, L.url], ...src.map(s => [s.n, s.l, s.c || s.n, s.u || ''])] : [[L.none, dict]]), ...(o.note ? [[L.note, o.note]] : []), [L.from, day, href]];
      return { text: '﻿' + csv([...o.rows, ...table]), mime: 'text/csv;charset=utf-8' };
    }
    if (o.text != null) {
      const one = (s) => String(s).replace(/[\r\n]+/g, ' ');
      const lines = o.own ? [] : [...(src.length ? src.map(s => `# source: ${one(s.n)}. ${L.licence}: ${one(s.l)}. ${L.credit}: ${one(s.c || s.n)}${s.u ? '. ' + s.u : ''}`) : [`# source: ${L.none}, ${dict}`]), ...(o.note ? ['# note: ' + one(o.note)] : []), `# downloaded: ${day} ${href}`];
      return { text: String(o.text).replace(/\n*$/, '\n') + lines.map(l => l + '\n').join(''), mime: 'text/csv;charset=utf-8' };
    }
    const member = { sources: src.map(s => ({ source: s.n, license: s.l, credit: s.c || s.n, license_url: s.u || null })), ...(src.length ? {} : { see: dict }), ...(o.note ? { note: o.note } : {}), downloaded: day, from: href };
    return { text: JSON.stringify(o.own ? o.data : Object.assign({}, o.data, { credits: member }), null, o.indent), mime: /\.geojson$/.test(o.name || '') ? 'application/geo+json' : 'application/json' };
  }

  const today = () => { const d = new Date(), p = (n) => String(n).padStart(2, '0'); return `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`; };

  /** Saves the file. Resolves to its name once the browser has been asked to save it. */
  async function save(o) {
    let blob = o.blob;
    if (!blob) { const f = build(o, o.own ? null : await credits(), typeof I18N !== 'undefined' && I18N.lang === 'es' ? 'es' : 'en', today(), location.href); blob = new Blob([f.text], { type: f.mime }); }
    const a = document.createElement('a'); a.href = URL.createObjectURL(blob); a.download = o.name; document.body.appendChild(a); a.click(); a.remove();
    setTimeout(() => URL.revokeObjectURL(a.href), 10000);
    return o.name;
  }

  return { save, build, sources, csv, cell };
})();
if (typeof module !== 'undefined') module.exports = Download;
