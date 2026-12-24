/* PR Data Observatory: "Close a road or a bridge", the second simulation of the Simulations page (simulations.html; docs/simulations.md).
   Nothing loads until the visitor opens it: then data/roads.bin (the road graph, 3.4 MB compressed) and data/road_closures.json (road_closures.py). js/closures.js
   works out who is left without a road to a hospital, or with a longer drive; this file is the map, the lists and the figures. Up to MAX roads can be closed at
   once, and the flood button closes every road of the flood case. Both are kept in the address (#x=<lng>,<lat>;<lng>,<lat>&f=1), beside the other simulation's part. Strings go through T(), as in simulations_page.js. */
(function (root) {
  'use strict';
  const MAX = 10, ROAD_ZOOM = 12;   // below this zoom a tap cannot tell one road from the next
  const BANDS = [[Infinity, '#9C1458'], [15, '#C8361D'], [5, '#F08A24']], FLOOD = '#2E7FC1';   // no open road, 15 minutes more, 5 minutes more

  /** The closed points written in the address: [[lng, lat], ...] inside Puerto Rico, MAX at most. */
  function readClosed(h) {
    const x = new URLSearchParams(String(h || '').replace(/^#/, '')).get('x') || '';
    return x.split(';').map(p => p.split(',').map(Number)).filter(p => p.length === 2 && p[0] > -68 && p[0] < -65 && p[1] > 17.5 && p[1] < 18.7).slice(0, MAX);
  }
  const readFlood = (h) => new URLSearchParams(String(h || '').replace(/^#/, '')).get('f') === '1';
  /** The address with these closed points and the flood case, keeping the rest of it. */
  function writeClosed(h, pts, flood) {
    const rest = String(h || '').replace(/^#/, '').split('&').filter(p => p && !/^[xf]=/.test(p));
    return [...rest, ...(pts.length ? ['x=' + pts.map(p => p.map(v => v.toFixed(5)).join(',')).join(';')] : []), ...(flood ? ['f=1'] : [])].join('&');
  }
  const color = (more) => BANDS.find(([m]) => more >= m)[1];
  /** A bridge of road_closures.json in words: "Bridge on PR-111, km 64.2, over Salto Arriba Creek". */
  function bridgeName(b, tr, es) {
    const road = b.road && b.road + (b.km != null && !b.off ? `, km ${b.km}` : ''), kind = b.over && b.over[0], water = b.over && (es ? `${kind === 'river' ? 'el Río' : 'la Quebrada'} ${b.over[1]}` : `${b.over[1]} ${kind === 'river' ? 'River' : 'Creek'}`);
    if (b.road && !b.off) return water ? tr('Bridge on {road}, over {water}', { road, water }) : tr('Bridge on {road}', { road });
    if (b.road) return water ? tr('Bridge on a local road near {road}, over {water}', { road, water }) : tr('Bridge on a local road near {road}', { road });
    return water ? tr('Bridge on a local road, over {water}', { water }) : tr('Bridge on a local road');
  }
  root.ClosuresPage = { readClosed, readFlood, writeClosed, color, bridgeName };

  const doc = root.document, $ = (s) => doc && doc.querySelector(s);
  if (!doc || !$('#rxOpen')) return;
  const es = () => root.I18N && root.I18N.lang === 'es', loc = () => (es() ? 'es-PR' : 'en-US');
  const fmt = (v, d = 0) => Number(v).toLocaleString(loc(), { minimumFractionDigits: d, maximumFractionDigits: d });
  const ISLAND = [[17.88, -67.28], [18.53, -65.57]];
  const say = (t) => { const s = $('#rxStatus'); s.textContent = t; s.hidden = !t; };
  let D, net, map, dots, marks, water, player, flood = false, closed = [];   // closed: [{ lng, lat, edges, name }]

  $('#rxOpen').addEventListener('click', open);
  if (readClosed(root.location.hash).length || readFlood(root.location.hash)) open();

  async function open() {
    const b = $('#rxOpen'); if (b.disabled) return;
    b.disabled = true; say(T('Loading the roads of Puerto Rico…'));
    try {
      const [buf, d] = await Promise.all([fetchRetry('data/roads.bin', (r) => r.arrayBuffer()), fetchJson('data/road_closures.json')]);
      D = d; net = root.Closures.create(new Roads(buf), D);
    } catch (e) { b.disabled = false; say(T('The data could not be loaded ({error}). Check your connection and reload.', { error: e.message })); return; }
    b.hidden = true; $('#rxBody').hidden = false; say('');
    start();
    $('#rxMap').dataset.done = '1';
  }

  function start() {
    map = L.map('rxMap', { minZoom: 8, maxZoom: 16, zoomSnap: 0.5 }).fitBounds(ISLAND, { animate: false });
    water = L.layerGroup().addTo(map); dots = L.layerGroup().addTo(map); marks = L.layerGroup().addTo(map);
    root.SimulationsPage.basemap(map);
    for (const [name, lng, lat] of net.hospitals) L.marker([lat, lng], { icon: L.divIcon({ className: 'rx-h', html: 'H', iconSize: [18, 18] }), keyboard: false, title: name, alt: name }).addTo(map);
    map.on('click', (e) => {
      if (map.getZoom() < ROAD_ZOOM) { say(T('Zoom in more to select a road.')); return; }
      const m = 14 * 156543 * Math.cos(e.latlng.lat * Math.PI / 180) / 2 ** map.getZoom();   // 14 pixels, in meters
      add(net.at(e.latlng.lng, e.latlng.lat, Math.min(400, m)));
    });
    map.on('zoomend', () => { if (flood) dots.eachLayer(d => d.setRadius(size(d.options.people))); });
    $('#rxClear').addEventListener('click', () => { player.stop(); closed = []; flood = false; say(''); show(); map.fitBounds(ISLAND); });
    $('#rxFlood').addEventListener('click', () => { player.stop(); flood = !flood; if (flood) closed = []; say(''); show(); if (flood) map.fitBounds(ISLAND); });
    legend(); lists();
    player = root.SimPlayer.create($('#rxPlayer'), { steps: D.events.map((_, i) => String(i + 1)), names: D.events.map((_, i) => T('Real closure {n}', { n: i + 1 })), group: T('Real closures'), ms: 5000, start: 0, on: (i) => event(i) });
    const first = readClosed(root.location.hash).map(([lng, lat]) => net.at(lng, lat, 60)).filter(Boolean);
    flood = readFlood(root.location.hash);
    if (first.length || flood) { closed = first; show(); if (!flood) fit(); } else event(0);
  }

  function add(c) {
    if (!c) { say(T('There is no road there. Select a point on a road.')); return; }
    player.stop();
    if (closed.length >= MAX) { say(T('You can close up to {n} roads at once.', { n: MAX })); return; }
    say(''); closed.push(c); show();
  }
  const bridge = (id) => { const b = D.bridges.find(x => x.id === id); return { ...net.at(b.at[0], b.at[1], 60), name: bridgeName(b, T, es()) }; };
  function only(id) { closed = [bridge(id)]; flood = false; say(''); show(); fit(); }
  function event(i) { only(D.events[i]); doc.querySelectorAll('#rxEvents [data-event]').forEach(li => li.classList.toggle('rx-on', +li.dataset.event === i)); $(`#rxPlayer input[value="${i}"]`).checked = true; }

  function fit() {
    const pts = closed.map(c => [c.lat, c.lng]).concat(last.blocks.map(b => net.point(b.i).reverse()));
    map.fitBounds(L.latLngBounds(pts).pad(0.15), { animate: false, maxZoom: 14 });
  }

  let last = { blocks: [] };
  function show() {
    last = net.run(closed, flood);
    marks.clearLayers(); dots.clearLayers(); water.clearLayers();
    const canvas = show.canvas = show.canvas || L.canvas({ padding: 0.3 });
    if (flood) water.addLayer(show.water = show.water || L.polyline(net.floodLines(), { renderer: canvas, color: FLOOD, weight: 2.5, opacity: 0.9, interactive: false }));
    $('#rxFlood').setAttribute('aria-pressed', String(flood)); $('#rxFloodNote').hidden = !flood;
    for (const { i, more } of last.blocks) {
      const [lng, lat] = net.point(i);
      L.circleMarker([lat, lng], { renderer: canvas, radius: size(i), people: i, stroke: !flood, weight: 1, color: '#fff', fillColor: color(more), fillOpacity: 0.9, interactive: false }).addTo(dots);
    }
    closed.forEach((c, i) => L.marker([c.lat, c.lng], { icon: L.divIcon({ className: 'rx-x', html: '×', iconSize: [28, 28] }), title: label(c, i), alt: label(c, i), interactive: false, keyboard: false }).addTo(marks));
    figures(); table(); chips();
    doc.querySelectorAll('#rxEvents .rx-on').forEach(li => li.classList.remove('rx-on'));
    doc.querySelectorAll('#rxPlayer input').forEach(r => { r.checked = false; });   // event() marks its own again
    root.history.replaceState(null, '', '#' + writeClosed(root.location.hash, closed.map(c => [c.lng, c.lat]), flood));
  }
  /** A block's dot. The flood case has thousands of them: they shrink with the map, or they would cover the roads. */
  const size = (i) => (3 + Math.min(7, Math.sqrt(net.residents[i]) / 4)) * (flood ? Math.min(1, Math.max(0.3, (map.getZoom() - 6) / 8)) : 1);
  const label = (c, i) => c.name || T('Closed road {n}', { n: i + 1 });

  function figures() {
    const r = last, card = (v, l) => `<div class="su-fig"><b>${esc(v)}</b><span>${esc(l)}</span></div>`;
    $('#rxFigures').innerHTML = card(fmt(r.cut), T('residents with no open road to a hospital')) + card(fmt(r.late), T('residents with a drive at least {n} minutes longer', { n: D.late_min }))
      + card(r.most >= 0.05 ? T('{n} min', { n: fmt(r.most, 1) }) : r.cut ? '—' : '0', T('the longest added drive'));
    $('#rxFloodNote').textContent = flood ? T('{own} of the residents with no open road live on a street that floods. The other {dry} live on a dry street, but every road from it to a hospital floods somewhere.', { own: fmt(r.own), dry: fmt(r.cut - r.own) }) : '';
  }
  function chips() {
    const all = flood ? `<li>${esc(T('{n} stretches of road in the flood area', { n: fmt(D.flood.from.length) }))} <button type="button" class="su-go" data-flood aria-label="${esc(T('Open the flooded roads again'))}">${esc(T('Open again'))}</button></li>` : '';
    $('#rxClosed').innerHTML = closed.length || flood ? all + closed.map((c, i) => `<li>${esc(label(c, i))} <button type="button" class="su-go" data-i="${i}" aria-label="${esc(T('Open again: {road}', { road: label(c, i) }))}">${esc(T('Open again'))}</button></li>`).join('') : `<li>${esc(T('No road is closed. Zoom in and select one on the map.'))}</li>`;
  }
  $('#rxClosed').addEventListener('click', (e) => { if (e.target.closest('[data-flood]')) { player.stop(); flood = false; say(''); show(); return; }
    const b = e.target.closest('[data-i]'); if (!b) return; player.stop(); closed.splice(+b.dataset.i, 1); say(''); show(); });

  function table() {
    const R = last.barrios, top = R.slice(0, 12);
    $('#rxTable').innerHTML = !R.length ? `<p class="pm-small">${esc(T('No barrio has residents cut off or with a drive at least {n} minutes longer.', { n: D.late_min }))}</p>` : `<table class="pm-table"><caption>${esc(R.length > top.length ? T('The {n} most affected barrios of {all}', { n: top.length, all: R.length }) : T('Affected barrios'))}</caption>
      <thead><tr><th scope="col">${esc(T('Barrio'))}</th><th scope="col" class="num">${esc(T('No open road'))}</th><th scope="col" class="num">${esc(T('{n} minutes more', { n: D.late_min + '+' }))}</th><th scope="col" class="num">${esc(T('Longest added drive'))}</th></tr></thead>
      <tbody>${top.map(b => `<tr><th scope="row">${esc(b.name)}, ${esc(b.municipio)}</th><td class="num">${fmt(b.cut)}</td><td class="num">${fmt(b.late)}</td><td class="num">${b.most ? esc(T('{n} min', { n: fmt(b.most, 1) })) : '—'}</td></tr>`).join('')}</tbody></table>`;
  }

  function legend() {
    const L3 = [T('no open road to a hospital'), T('at least 15 minutes more'), T('5 to 15 minutes more')];
    $('#rxLegend').innerHTML = BANDS.map(([, c], i) => `<span><i style="background:${c}"></i>${esc(L3[i])}</span>`).join('') + `<span><i class="rx-kx">×</i>${esc(T('closed road'))}</span><span><i style="background:${FLOOD}"></i>${esc(T('road in the flood area, closed'))}</span><span><i class="rx-kh">H</i>${esc(T('hospital'))}</span>`;
  }

  function lists() {
    const row = (id, k) => { const b = D.bridges.find(x => x.id === id), [barrio, m] = D.barrios[b.barrio];
      return `<tr><th scope="row"><button type="button" class="su-go" data-bridge="${id}">${esc(bridgeName(b, T, es()))}</button></th><td>${esc(barrio)}, ${esc(D.municipios[m])}</td><td class="num">${fmt(b[k])}</td>${k === 'late' ? `<td class="num">${esc(T('{n} min', { n: fmt(b.most_min, 1) }))}</td>` : ''}</tr>`; };
    const box = (k, cap, col) => `<table class="pm-table"><caption>${esc(cap)}</caption><thead><tr><th scope="col">${esc(T('Bridge'))}</th><th scope="col">${esc(T('Most affected barrio'))}</th><th scope="col" class="num">${esc(col)}</th>${k === 'late' ? `<th scope="col" class="num">${esc(T('Longest added drive'))}</th>` : ''}</tr></thead><tbody>${D.listed[k].map(id => row(id, k)).join('')}</tbody></table>`;
    $('#rxCut').innerHTML = box('cut', T('Bridges that are the only way out for the most residents'), T('Residents'));
    $('#rxLate').innerHTML = box('late', T('Bridges whose closure lengthens the drive of the most residents by {n} minutes or more', { n: D.late_min }), T('Residents'));
    for (const s of ['#rxCut', '#rxLate']) $(s).addEventListener('click', (e) => { const b = e.target.closest('[data-bridge]'); if (!b) return; player.stop(); only(b.dataset.bridge); $('#rxMap').scrollIntoView({ block: 'center' }); });
  }
})(typeof window !== 'undefined' ? window : globalThis);
