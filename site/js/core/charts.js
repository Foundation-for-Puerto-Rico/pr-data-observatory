/* PR Data Observatory core: the charts of the reading pages (roadmap VZ-2). Lines, bars, rows of bars, dot plots, small multiples and sparklines that look and behave
   the same on every page: colors in both themes, a tooltip the keyboard reaches, intervals, blanks that say why, a table of the numbers and "Save as CSV" through saveFile.
   Core.charts.line|bar|rows|dots(el, spec), small(el, spec), spark(values, o). The spec's keys and the rules are in docs/visualization.md (sections 10 and 1 to 9);
   render(type, spec, width) gives the markup without a page (tests/charts.test.js). */
(function (name, root, factory) {
  const dep = (n) => (typeof module === 'object' && module.exports ? require('./' + n + '.js') : root.Core[n]);   // the other core modules, in Node or in a page
  const api = factory(root, dep);
  if (typeof module === 'object' && module.exports) module.exports = api; else { root.Core = root.Core || {}; root.Core[name] = api; }
})('charts', typeof window !== 'undefined' ? window : globalThis, function (root, dep) {
  'use strict';
  const { T, num, escape } = dep('text');
  const E = escape;   // every text that reaches the markup is escaped once, here
  /** spec.go(k, i): what selecting row or bar k (of series i) means to the page, kept in data-go; the page's own click handler reads it (tourism_supply_list.js). */
  const goAt = (spec, k, i) => { if (!spec.go) return ''; const g = spec.go(k, i); return g == null || g === '' ? '' : ` data-go="${E(g)}"`; };
  const finite = (v) => v != null && isFinite(v);
  const CW = 6.6;   // the width of a character of the 12px axis text, near enough to keep labels apart
  const DASH = ['6 3', '2 3', '8 3 2 3', '4 4', '1 3'];   // the 4th series and later are dashed, so a line never has only its color (docs/palettes.md, finding 4)
  const fix = (v) => +v.toFixed(1);

  // ── scales ────────────────────────────────────────────────────────────────
  /** Round ticks over [lo, hi]: steps of 1, 2, 2.5 or 5 times a power of ten, about n of them. { lo, hi, step, ticks } */
  function ticks(lo, hi, n = 5) {
    if (!finite(lo) || !finite(hi)) { lo = 0; hi = 1; }
    if (lo > hi) [lo, hi] = [hi, lo];
    if (lo === hi) { if (lo === 0) hi = 1; else if (lo > 0) lo = 0; else hi = 0; }
    const raw = (hi - lo) / Math.max(1, n), p = Math.pow(10, Math.floor(Math.log10(raw))), f = raw / p;
    const step = (f <= 1 ? 1 : f <= 2 ? 2 : f <= 2.5 ? 2.5 : f <= 5 ? 5 : 10) * p;
    const a = Math.floor(lo / step + 1e-9) * step, b = Math.ceil(hi / step - 1e-9) * step, out = [];
    for (let v = a; v <= b + step / 2; v += step) out.push(+v.toPrecision(12));
    return { lo: out[0], hi: out[out.length - 1], step, ticks: out };
  }
  /** The extent of the values (and their intervals) of the series. */
  function extent(series, stacked) {
    let lo = Infinity, hi = -Infinity;
    const see = (v) => { if (finite(v)) { lo = Math.min(lo, v); hi = Math.max(hi, v); } };
    if (stacked) {
      const n = Math.max(0, ...series.map(s => s.values.length));
      for (let k = 0; k < n; k++) { let p = 0, m = 0; series.forEach(s => { const v = s.values[k]; if (finite(v)) { if (v >= 0) p += v; else m += v; } }); see(p); see(m); }
    } else series.forEach(s => { s.values.forEach(see); (s.lo || []).forEach(see); (s.hi || []).forEach(see); (s.lo2 || []).forEach(see); (s.hi2 || []).forEach(see); });
    return lo === Infinity ? [0, 1] : [lo, hi];
  }
  function domain(spec, type) {
    let [lo, hi] = spec.domain || extent(spec.series, spec.stacked);
    const zero = spec.zero != null ? spec.zero : type !== 'dots';
    if (zero && !spec.domain) { lo = Math.min(0, lo); hi = Math.max(0, hi); }
    return spec.domain ? { lo, hi, ticks: ticks(lo, hi, 4).ticks.filter(t => t >= lo - 1e-9 && t <= hi + 1e-9) } : ticks(lo, hi, 4);
  }
  /** The indices of the labels the axis prints: those `tick` allows, then, from the last backwards, only those at least `gap` px from the one kept before. */
  function thin(labels, pos, gap, tick) {
    const keep = [];
    for (let k = labels.length - 1; k >= 0; k--) {
      if (labels[k] == null || labels[k] === '' || (tick && !tick(labels[k], k))) continue;
      if (!keep.length || pos(keep[keep.length - 1]) - pos(k) >= gap) keep.push(k);
    }
    return keep.reverse();
  }
  /** The SVG path of a line through the points that have a value; a missing value breaks the line. */
  function path(values, x, y) {
    let d = '', pen = false;
    values.forEach((v, k) => { if (!finite(v)) { pen = false; return; } d += (pen ? 'L' : 'M') + fix(x(k)) + ',' + fix(y(v)); pen = true; });
    return d;
  }
  /** The band of an interval: the upper bounds forward, the lower back, one closed shape per run of values that have both. */
  function band(lo, hi, x, y) {
    let d = '', run = [];
    const flush = () => { if (run.length) d += 'M' + run.map(k => fix(x(k)) + ',' + fix(y(hi[k]))).join('L') + 'L' + run.slice().reverse().map(k => fix(x(k)) + ',' + fix(y(lo[k]))).join('L') + 'Z'; run = []; };
    lo.forEach((v, k) => { if (finite(v) && finite(hi[k])) run.push(k); else flush(); }); flush();
    return d;
  }

  // ── what each series looks like ─────────────────────────────────────────────
  function look(s, i) {
    const ref = s.role === 'ref';
    const color = s.color || (s.role === 'pr' ? 'var(--ch-pr)' : ref ? 'var(--ch-ref)' : `var(--ch-${(i % 8) + 1})`);
    const dash = s.dash === false ? '' : typeof s.dash === 'string' ? s.dash : s.dash || ref ? '5 4' : i >= 3 ? DASH[(i - 3) % DASH.length] : '';
    return { color, dash };
  }
  const blankOf = (spec) => spec.blank || T('No data');
  const fmtOf = (spec) => spec.format || ((v) => num(v, Math.abs(v) < 10 && v % 1 ? 1 : 0));
  /** spec.from: the index of the first projected label (null: none). A projected position says so in its tooltip and the table. */
  const projected = (spec, k) => spec.from != null && k >= spec.from;
  const tipOf = (spec) => { const t = spec.tip || ((k) => String(spec.labels[k])); return spec.from == null ? t : (k) => (projected(spec, k) ? T('{label} (projected)', { label: t(k) }) : t(k)); };
  const text = (v, spec) => (finite(v) ? fmtOf(spec)(v) : blankOf(spec));
  const oneInterval = (lo, hi, k, what, spec) => (lo && hi && finite(lo[k]) && finite(hi[k]) ? T('{what}: {a} to {b}', { what, a: fmtOf(spec)(lo[k]), b: fmtOf(spec)(hi[k]) }) : '');
  /** The interval of a value, and its outer interval (lo2, hi2: a wider band, such as 90% around 80%) when the series has one. */
  const intervalText = (s, k, spec) => [oneInterval(s.lo, s.hi, k, spec.interval || T('interval'), spec), oneInterval(s.lo2, s.hi2, k, spec.interval2 || T('wider interval'), spec)].filter(Boolean).join('; ');

  // ── the table behind a chart and its CSV ────────────────────────────────────
  /** The rows of the table: a heading row, then one row per label; an interval adds a low and a high column after its series. Values are numbers (null when missing). */
  function rowsOf(spec) {
    const head = [spec.head || '']; spec.series.forEach(s => { head.push(s.name); if (s.lo && s.hi) head.push(T('{name}, low', { name: s.name }), T('{name}, high', { name: s.name })); if (s.lo2 && s.hi2) head.push(T('{name}, wider low', { name: s.name }), T('{name}, wider high', { name: s.name })); });
    const nb = (a, k) => (finite(a[k]) ? a[k] : null);
    const body = spec.labels.map((l, k) => { const r = [tipOf(spec)(k)]; spec.series.forEach(s => { r.push(nb(s.values, k)); if (s.lo && s.hi) r.push(nb(s.lo, k), nb(s.hi, k)); if (s.lo2 && s.hi2) r.push(nb(s.lo2, k), nb(s.hi2, k)); }); return r; });
    return [head].concat(spec.order === 'desc' ? body.reverse() : body);
  }
  function tableHtml(spec) {
    const ks = spec.labels.map((l, k) => k); if (spec.order === 'desc') ks.reverse();
    const cell = (s, k) => `<td class="num">${finite(s.values[k]) ? E(fmtOf(spec)(s.values[k])) : `<span title="${E(blankOf(spec))}">—</span>`}${intervalText(s, k, spec) ? `<small>${E(intervalText(s, k, spec))}</small>` : ''}</td>`;
    return `<table class="ch-tbl"><caption class="sr-only">${E(spec.title || spec.aria || '')}</caption><thead><tr><th scope="col">${E(spec.head || '')}</th>${spec.series.map(s => `<th scope="col" class="num">${E(s.name)}</th>`).join('')}</tr></thead><tbody>${
      ks.map(k => `<tr><th scope="row">${E(tipOf(spec)(k))}</th>${spec.series.map(s => cell(s, k)).join('')}</tr>`).join('')}</tbody></table>`;
  }
  const hasBlank = (spec) => spec.series.some(s => spec.labels.some((l, k) => !finite(s.values[k])));
  function foot(spec) {
    if (spec.table === false && !spec.csv) return '';
    return `<div class="ch-foot">${spec.table === false ? '' : `<details class="ch-more"><summary>${E(T('Show the numbers'))}</summary><div class="ch-scroll">${tableHtml(spec)}</div>${hasBlank(spec) ? `<p class="ch-note">— ${E(blankOf(spec))}</p>` : ''}</details>`}${
      spec.csv ? `<button type="button" class="ch-csv"><span class="ms-icon" aria-hidden="true">download</span>${E(T('Save as CSV'))}</button>` : ''}</div>`;
  }
  function key(spec, kind) {
    const proj = spec.from != null && spec.key !== false ? `<li><svg width="22" height="10" aria-hidden="true"><rect class="ch-projkey" x="1" y="0" width="20" height="10" rx="2"/></svg>${E(spec.projected || T('Projection'))}</li>` : '';
    if ((spec.series.length < 2 || spec.key === false) && !proj) return '';
    if (spec.series.length < 2 || spec.key === false) return `<ul class="ch-key">${proj}</ul>`;
    return `<ul class="ch-key">${spec.series.map((s, i) => { const o = look(s, i); return `<li><svg width="22" height="10" aria-hidden="true">${kind === 'line'
      ? `<line x1="1" x2="21" y1="5" y2="5" stroke="${E(o.color)}" stroke-width="2.5"${o.dash ? ` stroke-dasharray="${E(o.dash)}"` : ''}/>` : kind === 'dots' ? `<circle cx="11" cy="5" r="4" fill="${E(o.color)}"/>` : `<rect x="2" y="0" width="18" height="10" rx="2" fill="${E(o.color)}"/>`}</svg>${E(s.name)}</li>`; }).join('')}${proj}</ul>`;
  }

  // ── the plots ────────────────────────────────────────────────────────────────
  /** Each plot returns { svg, at } where at(k) is where the tooltip of position k sits: { x, y } in px of the plot, and pick(px, py) the position under the pointer. */
  function axisY(sc, y, L, R, W, spec) {
    const f = spec.axis || fmtOf(spec);
    return sc.ticks.map(t => `<line class="ch-grid${t === 0 ? ' ch-zero' : ''}" x1="${L}" x2="${W - R}" y1="${fix(y(t))}" y2="${fix(y(t))}"/><text class="ch-tick" x="${L - 6}" y="${fix(y(t) + 4)}" text-anchor="end">${E(f(t))}</text>`).join('');
  }
  const shortOf = (spec) => spec.short || ((l) => l);
  const axisGap = (spec, pad) => Math.max(...spec.labels.map((l, k) => String(shortOf(spec)(l, k)).length)) * CW + pad;
  const leftFor = (sc, spec) => Math.max(28, Math.ceil(Math.max(...sc.ticks.map(t => String((spec.axis || fmtOf(spec))(t)).length)) * CW) + 12);

  function linePlot(spec, W) {
    const n = spec.labels.length, H = spec.height || (W < 480 ? 220 : 280), sc = domain(spec, 'line'), compact = spec.compact;
    const names = spec.series.map(s => String(s.name));
    const ends = !compact && spec.ends !== false && W >= 480 && spec.series.length >= 2 && spec.series.length <= 4 && names.every(s => s.length <= 24);
    const L = leftFor(sc, spec), R = ends ? Math.ceil(Math.max(...names.map(s => s.length)) * CW) + 16 : 12, Tp = 10, B = 26;
    const x = (k) => L + (W - L - R) * (n > 1 ? k / (n - 1) : 0.5), y = (v) => Tp + (H - Tp - B) * (1 - (v - sc.lo) / (sc.hi - sc.lo));
    const half = (k) => String(shortOf(spec)(spec.labels[k], k)).length * CW / 2;   // the first label is drawn from its point onwards, the last up to it
    const lab = thin(spec.labels, (k) => (k === 0 && n > 1 ? x(k) + half(k) : k === n - 1 && n > 1 ? x(k) - half(k) : x(k)), axisGap(spec, 10), spec.tick);
    let marks = '', tags = [];
    const from = spec.from != null && spec.from > 0 && spec.from < n ? spec.from : null;
    if (from != null) { const x0 = (x(from - 1) + x(from)) / 2; marks += `<rect class="ch-projarea" x="${fix(x0)}" y="${Tp}" width="${fix(W - R - x0)}" height="${H - Tp - B}"/><text class="ch-projlab" x="${fix(x0 + 6)}" y="${Tp + 13}">${E(spec.projected || T('Projection'))}</text>`; }
    spec.series.forEach((s, i) => {
      const o = look(s, i), st = `style="--c:${E(o.color)}"`;
      if (s.lo2 && s.hi2) marks += `<path class="ch-band ch-band2" ${st} d="${band(s.lo2, s.hi2, x, y)}"/>`;
      if (s.lo && s.hi) marks += `<path class="ch-band" ${st} d="${band(s.lo, s.hi, x, y)}"/>`;
      const cls = `ch-line${s.role === 'ref' ? ' ch-ref' : ''}`, dsh = o.dash ? ` stroke-dasharray="${E(o.dash)}"` : '';
      if (from == null) marks += `<path class="${cls}" ${st} d="${path(s.values, x, y)}"${dsh}/>`;
      else {   // history solid; the projection dashed, joined to the last value before it
        const past = s.values.map((v, k) => (k < from ? v : null)), next = s.values.map((v, k) => (k >= from - 1 ? v : null));
        marks += `<path class="${cls}" ${st} d="${path(past, x, y)}"${dsh}/><path class="${cls} ch-projline" ${st} d="${path(next, x, y)}" stroke-dasharray="${E(o.dash || '5 4')}"/>`;
      }
      s.values.forEach((v, k) => { if (finite(v) && !finite(s.values[k - 1]) && !finite(s.values[k + 1])) marks += `<circle class="ch-dot" ${st} cx="${fix(x(k))}" cy="${fix(y(v))}" r="3.5"/>`; });   // a value alone between blanks
      let last = -1; s.values.forEach((v, k) => { if (finite(v)) last = k; });
      if (last >= 0) { marks += `<circle class="ch-end" ${st} cx="${fix(x(last))}" cy="${fix(y(s.values[last]))}" r="3"/>`; if (ends) tags.push({ y: y(s.values[last]), name: s.name, st }); }
    });
    tags.sort((a, b) => a.y - b.y).forEach((t, i) => { if (i && t.y - tags[i - 1].y < 14) t.y = tags[i - 1].y + 14; });   // apart, top to bottom
    const svg = `<svg class="ch-svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" aria-hidden="true" focusable="false">${axisY(sc, y, L, R, W, spec)}${
      lab.map(k => `<text class="ch-tick" x="${fix(x(k))}" y="${H - 8}" text-anchor="${k === 0 && n > 1 ? 'start' : k === n - 1 && n > 1 ? 'end' : 'middle'}">${E(shortOf(spec)(spec.labels[k], k))}</text>`).join('')}${marks}${
      tags.map(t => `<text class="ch-endtag" ${t.st} x="${W - R + 8}" y="${fix(t.y + 4)}">${E(t.name)}</text>`).join('')}<line class="ch-cursor" x1="0" x2="0" y1="${Tp}" y2="${H - B}" visibility="hidden"/><g class="ch-focus"></g></svg>`;
    const pts = (k) => spec.series.map((s, i) => (finite(s.values[k]) ? `<circle class="ch-hot" style="--c:${E(look(s, i).color)}" cx="${fix(x(k))}" cy="${fix(y(s.values[k]))}" r="5"/>` : '')).join('');
    return { svg, H, at: (k) => ({ x: x(k), y: Tp }), pick: (px) => Math.max(0, Math.min(n - 1, Math.round((px - L) / ((W - L - R) / Math.max(1, n - 1))))), cursor: (k) => x(k), pts, n };
  }

  function barPlot(spec, W) {
    const n = spec.labels.length, H = spec.height || (W < 480 ? 220 : 260), sc = domain(spec, 'bar'), S = spec.series, m = S.length, st = !!spec.stacked;
    const L = leftFor(sc, spec), R = 10, Tp = spec.values ? 18 : 10, B = 26, slot = (W - L - R) / Math.max(1, n);
    const y = (v) => Tp + (H - Tp - B) * (sc.hi - v) / (sc.hi - sc.lo), bw = Math.max(1, (st ? slot * 0.7 : slot * 0.8 / m) - (st || m === 1 ? 0 : 1)), mid = (k) => L + slot * (k + 0.5);
    const lab = thin(spec.labels, mid, axisGap(spec, 8), spec.tick);
    let marks = '';
    for (let k = 0; k < n; k++) {
      let up = 0, dn = 0;
      S.forEach((s, i) => {
        const v = s.values[k]; if (!finite(v)) return;
        const o = look(s, i), sty = `style="--c:${E(o.color)}"`;
        let a, b, x0;
        if (st) { x0 = mid(k) - bw / 2; if (v >= 0) { a = up; b = up += v; } else { a = dn; b = dn += v; } } else { x0 = L + slot * k + slot * 0.1 + (bw + (m > 1 ? 1 : 0)) * i; a = 0; b = v; }
        const top = Math.min(y(a), y(b)), h = Math.abs(y(a) - y(b));
        marks += `<rect class="ch-bar${projected(spec, k) ? ' ch-proj' : ''}${bw < 3 ? ' ch-thin' : ''}" ${sty} x="${fix(x0)}" y="${fix(top)}" width="${fix(bw)}" height="${fix(Math.max(h, v ? 0.5 : 0))}"/>`;
        if (!st && s.lo && s.hi && finite(s.lo[k]) && finite(s.hi[k])) { const cx = fix(x0 + bw / 2); marks += `<path class="ch-whisker" d="M${cx},${fix(y(s.hi[k]))}V${fix(y(s.lo[k]))}M${fix(cx - 3)},${fix(y(s.hi[k]))}h6M${fix(cx - 3)},${fix(y(s.lo[k]))}h6"/>`; }
        if (spec.values && !st && bw >= String(fmtOf(spec)(v)).length * 5.6) marks += `<text class="ch-val" x="${fix(x0 + bw / 2)}" y="${fix(v >= 0 ? top - 4 : top + h + 12)}" text-anchor="middle">${E(fmtOf(spec)(v))}</text>`;
      });
    }
    const svg = `<svg class="ch-svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" aria-hidden="true" focusable="false">${axisY(sc, y, L, R, W, spec)}<rect class="ch-slot" x="0" y="${Tp}" width="${fix(slot)}" height="${H - Tp - B}" visibility="hidden"/>${marks}${
      sc.lo < 0 ? `<line class="ch-axis" x1="${L}" x2="${W - R}" y1="${fix(y(0))}" y2="${fix(y(0))}"/>` : ''}${lab.map(k => `<text class="ch-tick" x="${fix(mid(k))}" y="${H - 8}" text-anchor="middle">${E(shortOf(spec)(spec.labels[k], k))}</text>`).join('')}<g class="ch-focus"></g></svg>`;
    return { svg, H, at: (k) => ({ x: mid(k), y: Tp }), pick: (px) => Math.max(0, Math.min(n - 1, Math.floor((px - L) / slot))), slot: (k) => [L + slot * k, slot], n };
  }

  /** Rows: horizontal bars (type 'rows') or dots with intervals (type 'dots'), one row per label; the names sit at the left, cut with "…" when long. */
  function rowPlot(spec, W, type) {
    const n = spec.labels.length, S = spec.series, m = S.length, dots = type === 'dots', sc = domain(spec, type);
    const st = !dots && !!spec.stacked, rowH = dots ? (m > 1 ? 12 * m + 14 : 26) : m > 1 && !st ? 10 * m + 10 : 24, Tp = 6, B = 22, H = spec.height || Tp + B + rowH * n;
    // the names at 12.5px: a capital or a digit is wider than a small letter; a name longer than the room is cut with "…", its whole name kept in a title
    const nameW = (s) => [...s].reduce((a, c) => a + (/[A-Z0-9ÁÉÍÓÚÑ%$]/.test(c) ? 9.2 : c === ' ' ? 3.8 : 7), 0), room = Math.min(W * 0.4, 300);
    const cutName = (s) => { if (nameW(s) <= room) return s; let t = s; while (t.length > 1 && nameW(t + '…') > room) t = t.slice(0, -1); return t.trimEnd() + '…'; };
    const L = Math.ceil(Math.min(room, Math.max(...spec.labels.map(l => nameW(String(l)))))) + 14;
    const tot = spec.labels.map((l, k) => S.reduce((a, s) => a + (finite(s.values[k]) && s.values[k] > 0 ? s.values[k] : 0), 0));   // a stacked row's length
    const vals = !dots && (spec.values != null ? spec.values : m === 1), R = vals ? Math.ceil(Math.max(...(st ? tot : S.flatMap(s => s.values.filter(finite))).map(v => String(fmtOf(spec)(v)).length), 1) * CW) + 12 : 14;
    const x = (v) => L + (W - L - R) * (v - sc.lo) / (sc.hi - sc.lo), cy = (k) => Tp + rowH * (k + 0.5);
    const ax = thin(sc.ticks.map(String), (k) => x(sc.ticks[k]), Math.max(...sc.ticks.map(t => String((spec.axis || fmtOf(spec))(t)).length)) * CW + 10);
    let marks = '';
    spec.labels.forEach((l, k) => {
      const hot = spec.mark === k;
      marks += `<text class="ch-name${hot ? ' ch-hotname' : ''}${spec.go ? ' ch-go' : ''}" x="${L - 8}" y="${fix(cy(k) + 4)}" text-anchor="end"${goAt(spec, k)}${spec.go ? ` data-gok="${k}"` : ''}>${cutName(String(l)) !== String(l) ? `<title>${E(l)}</title>` : ''}${E(cutName(String(l)))}</text>`;
      if (st) {   // stacked: the parts of one row end to end, from zero, the total at the end
        let acc = 0;
        S.forEach((s, i) => { const v = s.values[k]; if (!finite(v) || v <= 0) return; const a = x(acc), b = x(acc + v); acc += v;
          marks += `<rect class="ch-bar${spec.go ? ' ch-go' : ''}" style="--c:${E(look(s, i).color)}" x="${fix(a)}" y="${fix(cy(k) - 7)}" width="${fix(Math.max(0.5, b - a))}" height="14"${goAt(spec, k, i)}/>`; });
        if (vals) marks += `<text class="ch-val" x="${fix(x(acc) + 5)}" y="${fix(cy(k) + 4)}">${E(fmtOf(spec)(tot[k]))}</text>`;
        return;
      }
      S.forEach((s, i) => {
        const v = s.values[k], o = look(s, i), sty = `style="--c:${hot && m === 1 ? 'var(--ch-mark)' : E(o.color)}"`;
        if (dots) {
          const yy = cy(k) + (m > 1 ? (i - (m - 1) / 2) * 12 : 0);   // two series or more: one line each, so their intervals never hide each other
          if (s.lo && s.hi && finite(s.lo[k]) && finite(s.hi[k])) marks += `<line class="ch-int" ${sty} x1="${fix(x(s.lo[k]))}" x2="${fix(x(s.hi[k]))}" y1="${fix(yy)}" y2="${fix(yy)}"/>`;
          if (finite(v)) marks += `<circle class="ch-pt" ${sty} cx="${fix(x(v))}" cy="${fix(yy)}" r="5"/>`;
          return;
        }
        if (!finite(v)) return;
        const h = m > 1 ? 9 : 14, top = cy(k) - (m > 1 ? (m * 10) / 2 - i * 10 : h / 2), a = x(Math.max(sc.lo, 0)), b = x(v);
        marks += `<rect class="ch-bar${spec.go ? ' ch-go' : ''}" ${sty} x="${fix(Math.min(a, b))}" y="${fix(top)}" width="${fix(Math.max(0.5, Math.abs(b - a)))}" height="${h}"${goAt(spec, k, i)}/>`;
        if (s.lo && s.hi && finite(s.lo[k]) && finite(s.hi[k])) marks += `<path class="ch-whisker" d="M${fix(x(s.lo[k]))},${fix(top + h / 2)}H${fix(x(s.hi[k]))}"/>`;
        if (vals) marks += `<text class="ch-val" x="${fix(Math.max(a, b) + 5)}" y="${fix(top + h / 2 + 4)}">${E(fmtOf(spec)(v))}</text>`;
      });
    });
    const f = spec.axis || fmtOf(spec);
    const svg = `<svg class="ch-svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" aria-hidden="true" focusable="false">${
      sc.ticks.map((t, j) => `<line class="ch-grid${t === 0 ? ' ch-zero' : ''}" x1="${fix(x(t))}" x2="${fix(x(t))}" y1="${Tp}" y2="${H - B}"/>${ax.includes(j) ? `<text class="ch-tick" x="${fix(x(t))}" y="${H - 6}" text-anchor="middle">${E(f(t))}</text>` : ''}`).join('')}<rect class="ch-row" x="0" y="0" width="${W}" height="${rowH}" visibility="hidden"/>${marks}<g class="ch-focus"></g></svg>`;
    return { svg, H, at: (k) => ({ x: Math.min(W - 40, L + 10), y: cy(k) + rowH / 2 }), pick: (px, py) => Math.max(0, Math.min(n - 1, Math.floor((py - Tp) / rowH))), row: (k) => [Tp + rowH * k, rowH], n };
  }

  // ── the whole figure ──────────────────────────────────────────────────────────
  const PLOT = { line: linePlot, bar: barPlot, rows: (s, W) => rowPlot(s, W, 'rows'), dots: (s, W) => rowPlot(s, W, 'dots') };
  const HELP = { line: 'Use the left and right arrow keys to read each value.', bar: 'Use the left and right arrow keys to read each value.', rows: 'Use the up and down arrow keys to read each row.', dots: 'Use the up and down arrow keys to read each row.' };
  /** The markup of a chart at a width in px: { html, plot } (plot holds the geometry the tooltip needs). */
  function render(type, spec, W = 720) {
    check(spec);
    const plot = PLOT[type](spec, Math.max(240, Math.round(W)));
    const help = T(HELP[type]) + (spec.go ? ' ' + (spec.goHelp || T('Press Enter to choose it.')) : '');
    const html = `${spec.title ? `<h3 class="ch-title">${E(spec.title)}</h3>` : ''}<div class="ch-plot" tabindex="0" role="group" aria-roledescription="${E(T('chart'))}" aria-label="${E((spec.aria || spec.title || '') + '. ' + help)}">${plot.svg}<div class="ch-tip" hidden></div></div><p class="sr-only ch-live" aria-live="polite"></p>${
      key(spec, type === 'line' ? 'line' : type === 'dots' ? 'dots' : 'bar')}${foot(spec)}`;
    return { html, plot };
  }
  function check(spec) {
    if (!spec || !Array.isArray(spec.labels) || !Array.isArray(spec.series)) throw new Error('charts: a spec needs labels and series');
    spec.series.forEach(s => { if (!Array.isArray(s.values) || s.values.length !== spec.labels.length) throw new Error(`charts: the series "${s.name}" has ${s.values && s.values.length} values for ${spec.labels.length} labels`); });
  }
  /** The tooltip of position k, as markup: the heading, then each series' value (strong) and name, and its interval. */
  const shown = (spec, k) => spec.series.map((s, i) => [s, i]).filter(([s]) => !spec.stacked || finite(s.values[k]));   // a stacked chart names only the parts a position has
  function tipHtml(spec, k) {
    return `<b class="ch-tiph">${E(tipOf(spec)(k))}</b>${shown(spec, k).map(([s, i]) => { const o = look(s, i), iv = intervalText(s, k, spec); return `<span class="ch-tipr"><svg width="14" height="8" aria-hidden="true"><line x1="0" x2="14" y1="4" y2="4" stroke="${E(o.color)}" stroke-width="3"${o.dash ? ` stroke-dasharray="${E(o.dash)}"` : ''}/></svg><strong>${E(text(s.values[k], spec))}</strong> ${E(s.name)}${iv ? `<small>${E(iv)}</small>` : ''}</span>`; }).join('')}`;
  }
  /** What the screen reader hears for position k. */
  const sayOf = (spec, k) => [tipOf(spec)(k)].concat(shown(spec, k).map(([s]) => `${spec.series.length > 1 ? s.name + ': ' : ''}${text(s.values[k], spec)}${intervalText(s, k, spec) ? ' (' + intervalText(s, k, spec) + ')' : ''}`)).join('. ');

  // ── in a page ─────────────────────────────────────────────────────────────────
  const STATE = typeof WeakMap === 'function' ? new WeakMap() : null;
  function mount(el, type, spec) {
    if (!el) return null;
    let st = STATE.get(el);
    if (!st) {
      st = { k: null }; STATE.set(el, st);
      el.classList.add('ch');
      el.addEventListener('pointermove', (e) => { const p = e.target.closest && e.target.closest('.ch-plot'); if (p) show(el, st, st.plot.pick(...where(p, e)), false); });
      el.addEventListener('pointerdown', (e) => { const p = e.target.closest && e.target.closest('.ch-plot'); if (p) show(el, st, st.plot.pick(...where(p, e)), false); });
      el.addEventListener('pointerleave', () => { if (!el.contains(document.activeElement) || !document.activeElement.classList.contains('ch-plot')) hide(el, st); });
      el.addEventListener('focusin', (e) => { if (e.target.classList.contains('ch-plot')) show(el, st, st.k != null ? st.k : st.plot.n - 1, true); });
      el.addEventListener('focusout', (e) => { if (e.target.classList.contains('ch-plot')) hide(el, st); });
      el.addEventListener('keydown', (e) => {
        if (!e.target.classList.contains('ch-plot')) return;
        const n = st.plot.n, k = st.k == null ? n - 1 : st.k, back = st.type === 'line' || st.type === 'bar' ? 'ArrowLeft' : 'ArrowUp', fwd = back === 'ArrowLeft' ? 'ArrowRight' : 'ArrowDown';
        if (st.spec.go && (e.key === 'Enter' || e.key === ' ') && st.k != null) {   // Enter selects the row read last, as a click on its name would
          const t = el.querySelector(`[data-gok="${st.k}"]`);
          if (t) { e.preventDefault(); t.dispatchEvent(new MouseEvent('click', { bubbles: true })); }
          return;
        }
        const to = e.key === back ? k - 1 : e.key === fwd ? k + 1 : e.key === 'Home' ? 0 : e.key === 'End' ? n - 1 : e.key === 'Escape' ? -2 : null;
        if (to == null) return;
        e.preventDefault();
        if (to === -2) hide(el, st); else show(el, st, Math.max(0, Math.min(n - 1, to)), true);
      });
      el.addEventListener('click', (e) => { if (e.target.closest && e.target.closest('.ch-csv')) save(st.spec); });
      if (typeof ResizeObserver === 'function') {
        let w = 0, raf = 0;
        new ResizeObserver(() => { const nw = el.clientWidth; if (Math.abs(nw - w) < 4) return; w = nw; cancelAnimationFrame(raf); raf = requestAnimationFrame(() => draw(el, st)); }).observe(el);
      }
    }
    const open = el.querySelector('.ch-more') && el.querySelector('.ch-more').open;
    Object.assign(st, { type, spec, k: st.spec && st.spec.labels.length === spec.labels.length ? st.k : null });
    draw(el, st);
    if (open) el.querySelector('.ch-more').open = true;
    return el;
  }
  const where = (p, e) => { const r = p.getBoundingClientRect(); return [e.clientX - r.left, e.clientY - r.top]; };
  function draw(el, st) {
    const open = el.querySelector('.ch-more') && el.querySelector('.ch-more').open, focused = document.activeElement && el.contains(document.activeElement) && document.activeElement.classList.contains('ch-plot');
    const r = render(st.type, st.spec, el.clientWidth || 720);
    el.innerHTML = r.html; st.plot = r.plot;
    if (open) el.querySelector('.ch-more').open = true;
    if (focused) { el.querySelector('.ch-plot').focus({ preventScroll: true }); if (st.k != null) show(el, st, st.k, true); }
  }
  function show(el, st, k, say) {
    if (k == null || k < 0) return;
    st.k = k;
    const tip = el.querySelector('.ch-tip'), p = st.plot, a = p.at(k), svg = el.querySelector('.ch-svg'), W = +svg.getAttribute('width');
    const cur = el.querySelector('.ch-cursor'); if (cur) { cur.setAttribute('x1', fix(p.cursor(k))); cur.setAttribute('x2', fix(p.cursor(k))); cur.setAttribute('visibility', 'visible'); }
    const slot = el.querySelector('.ch-slot'); if (slot) { const [x0, w] = p.slot(k); slot.setAttribute('x', fix(x0)); slot.setAttribute('width', fix(w)); slot.setAttribute('visibility', 'visible'); }
    const row = el.querySelector('.ch-row'); if (row) { const [y0, h] = p.row(k); row.setAttribute('y', fix(y0)); row.setAttribute('height', fix(h)); row.setAttribute('visibility', 'visible'); }
    const g = el.querySelector('.ch-focus'); if (g) g.innerHTML = p.pts ? p.pts(k) : '';
    tip.innerHTML = tipHtml(st.spec, k); tip.hidden = false;
    const tw = tip.offsetWidth || 160, left = a.x + 12 + tw > W ? Math.max(0, a.x - 12 - tw) : a.x + 12;
    const narrow = W < 480 && (st.type === 'line' || st.type === 'bar');   // on a phone the tooltip sits under the plot, so it hides no line
    tip.style.left = (narrow ? 0 : left) + 'px'; tip.style.top = (narrow ? p.H + 4 : st.type === 'rows' || st.type === 'dots' ? a.y : a.y + 4) + 'px';
    if (say) el.querySelector('.ch-live').textContent = sayOf(st.spec, k);
  }
  function hide(el, st) {
    const tip = el.querySelector('.ch-tip'); if (tip) tip.hidden = true;
    for (const s of ['.ch-cursor', '.ch-slot', '.ch-row']) { const n = el.querySelector(s); if (n) n.setAttribute('visibility', 'hidden'); }
    const g = el.querySelector('.ch-focus'); if (g) g.innerHTML = '';
  }
  function save(spec) {
    const c = spec.csv; if (!c || typeof saveFile !== 'function') return;
    saveFile({ name: c.name, rows: rowsOf(spec), from: c.from, note: c.note, blank: c.blank });
  }

  /** Small multiples: spec.panels [{ title, series }] over the same labels, on one scale (the extent of every panel), in a grid; one table and one CSV for all. */
  function small(el, spec) {
    if (!el) return null;
    const all = spec.panels.flatMap(p => p.series), [lo, hi] = extent(all), sc = ticks(spec.zero === false ? lo : Math.min(0, lo), spec.zero === false ? hi : Math.max(0, hi), 3);
    el.classList.add('ch-small');
    const flat = { title: spec.title, aria: spec.aria, labels: spec.labels, tip: spec.tip, head: spec.head, format: spec.format, blank: spec.blank, interval: spec.interval, order: spec.order, csv: spec.csv,
      series: spec.panels.flatMap(p => p.series.map(s => Object.assign({}, s, { name: p.series.length > 1 ? T('{panel}: {name}', { panel: p.title, name: s.name }) : p.title }))) };
    el.innerHTML = `${spec.title ? `<h3 class="ch-title">${E(spec.title)}</h3>` : ''}<div class="ch-grid-panels">${spec.panels.map(() => '<div class="ch-panel"></div>').join('')}</div><div class="ch-sfoot"></div>`;
    const cells = el.querySelectorAll('.ch-panel');
    spec.panels.forEach((p, i) => mount(cells[i], 'line', { title: p.title, aria: p.title, labels: spec.labels, tick: spec.tick, short: spec.short, tip: spec.tip, format: spec.format, axis: spec.axis, blank: spec.blank, interval: spec.interval,
      series: p.series, domain: [sc.lo, sc.hi], height: spec.height || 150, compact: true, table: false, key: false }));
    const f = el.querySelector('.ch-sfoot'); f.innerHTML = foot(flat);
    f.addEventListener('click', (e) => { if (e.target.closest('.ch-csv')) save(flat); });
    return el;
  }

  /** A sparkline: SVG markup of the values (blanks break the line) with a dot on the last value, or on `mark` (an index). Decorative: say the figure in the text beside it. */
  function spark(values, o = {}) {
    const w = o.width || 80, h = o.height || 20, v = values.filter(finite);
    if (!v.length) return '';
    let lo = Math.min(...v), hi = Math.max(...v); if (lo === hi) { lo -= 1; hi += 1; }
    const x = (k) => 1.5 + (w - 3) * (values.length > 1 ? k / (values.length - 1) : 0.5), y = (u) => 2 + (h - 4) * (1 - (u - lo) / (hi - lo));
    let k = o.mark != null ? o.mark : values.length - 1; while (k >= 0 && !finite(values[k])) k--;
    return `<svg class="ch-spark${o.cls ? ' ' + E(o.cls) : ''}" width="${w}" height="${h}" viewBox="0 0 ${w} ${h}" aria-hidden="true" focusable="false"><path d="${path(values, x, y)}"/>${k >= 0 ? `<circle cx="${fix(x(k))}" cy="${fix(y(values[k]))}" r="2"/>` : ''}</svg>`;
  }

  return {
    line: (el, spec) => mount(el, 'line', spec), bar: (el, spec) => mount(el, 'bar', spec), rows: (el, spec) => mount(el, 'rows', spec), dots: (el, spec) => mount(el, 'dots', spec), small, spark,
    render, ticks, thin, path, band, rowsOf, tableHtml, tipHtml, sayOf, extent, look, DASH,
  };
});
