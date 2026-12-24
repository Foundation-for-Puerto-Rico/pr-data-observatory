/* PR Data Observatory: the road closure model of the Simulations page (simulations.html; docs/simulations.md), and of its tests. No page code here.

     const net = Closures.create(new Roads(buffer of data/roads.bin), data/road_closures.json);
     const c = net.at(lng, lat, 60);           // the closure at the road nearest to a point: { lng, lat, edges: [[edge, share along it 0-1], ...] } or null
     const r = net.run([c]);                   // { cut, own, late, most, blocks: [{ i, more }], barrios: [{ name, municipio, cut, late, most }] }
     const f = net.run([c], true);             // the same with every road of the flood case closed too

   The model is the one of road_closures.py, which says how it works: roads read in both directions at the planning speed of their class, each 2020 Census block at
   its nearest road, and its fastest drive to any hospital before and after. `more` is the drive's added minutes, Infinity with no open road. `own` counts the residents
   cut off because their own stretch of road is closed. */
(function (root) {
  'use strict';
  const TWIN_M = 45, SAME_WAY = -0.3;
  const KX = (lat) => Math.cos(lat * Math.PI / 180) * 111320, KY = 110574;

  // a binary min-heap on flat arrays: keys in a Float64Array, nodes beside them
  function heap(size) {
    let K = new Float64Array(size), V = new Int32Array(size), n = 0;
    return {
      get size() { return n; },
      push(k, v) {
        if (n === K.length) { const a = new Float64Array(n * 2), b = new Int32Array(n * 2); a.set(K); b.set(V); K = a; V = b; }
        let i = n++;
        while (i > 0) { const j = (i - 1) >> 1; if (K[j] <= k) break; K[i] = K[j]; V[i] = V[j]; i = j; }
        K[i] = k; V[i] = v;
      },
      top() { return K[0]; },
      pop() {
        const out = V[0], k = K[--n], v = V[n]; let i = 0;
        for (;;) { let c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && K[c + 1] < K[c]) c++; if (K[c] >= k) break; K[i] = K[c]; V[i] = V[c]; i = c; }
        K[i] = k; V[i] = v;
        return out;
      },
    };
  }

  function create(R, D) {
    if (R.nE !== D.roads.edges) throw new Error('road_closures.json was made from another roads.bin');
    const { eu, ev, cost, nN, nE } = R, P = D.people, n = P.residents.length;
    // both directions of every road, in compressed rows: node -> (neighbor, road)
    const from = new Int32Array(nN + 1), to = new Int32Array(nE * 2), by = new Int32Array(nE * 2);
    for (let e = 0; e < nE; e++) { from[eu[e] + 1]++; from[ev[e] + 1]++; }
    for (let i = 0; i < nN; i++) from[i + 1] += from[i];
    const fill = from.slice(0, nN);
    for (let e = 0; e < nE; e++) { let k = fill[eu[e]]++; to[k] = ev[e]; by[k] = e; k = fill[ev[e]]++; to[k] = eu[e]; by[k] = e; }
    const edge = new Int32Array(n), along = new Float64Array(n);
    for (let i = 0, e = 0; i < n; i++) { e += P.edge_step[i]; edge[i] = e; along[i] = P.along[i] / 1000; }

    // the flood case: each flooded road, closed at the first and at the last flooded point
    const wet = new Map(), F = D.flood;
    for (let i = 0, e = 0; i < F.from.length; i++) { e += F.edge_step[i]; wet.set(e, [F.from[i] / 10000, F.to[i] / 10000]); }

    /** Seconds from a point of road e to its two ends, Infinity for an end behind a closed point. */
    function ends(e, a, shut) {
      const at = shut.get(e);
      return [!at || at.every(c => a < c) ? a * cost[e] : Infinity, !at || at.every(c => a > c) ? (1 - a) * cost[e] : Infinity];
    }
    /** Seconds from every node to the nearest hospital by open roads. */
    function search(shut) {
      const secs = new Float64Array(nN).fill(Infinity), h = heap(4096), put = (v, s) => { if (s < secs[v]) { secs[v] = s; h.push(s, v); } };
      for (const [, e, a] of D.hospitals) { const [u, v] = ends(e, a / 1000, shut); put(eu[e], u); put(ev[e], v); }
      const closed = new Uint8Array(nE); for (const e of shut.keys()) closed[e] = 1;
      while (h.size) {
        const s = h.top(), v = h.pop();
        if (s > secs[v]) continue;   // stale entry
        for (let k = from[v]; k < from[v + 1]; k++) if (!closed[by[k]]) put(to[k], s + cost[by[k]]);
      }
      return secs;
    }
    function drives(shut) {
      const secs = search(shut), out = new Float64Array(n);
      for (let i = 0; i < n; i++) { const e = edge[i], [u, v] = ends(e, along[i], shut); out[i] = Math.min(secs[eu[e]] + u, secs[ev[e]] + v); }
      return out;
    }
    const base = drives(new Map());

    const heading = (e) => { const a = eu[e], b = ev[e]; return Math.atan2(R.latOf(b) - R.latOf(a), R.lonOf(b) - R.lonOf(a)); };
    /** The other roadway of a divided road beside a point of road e, or null. */
    function twin(e, lng, lat) {
      let best = null;
      const cell = 0.002, cx = Math.floor((lng + 70) / cell), cy = Math.floor((lat - 17) / cell), seen = new Set([e]);
      for (let dx = -1; dx <= 1; dx++) for (let dy = -1; dy <= 1; dy++) for (const i of R.grid.get((cx + dx) * 2048 + cy + dy) || []) {
        if (seen.has(i)) continue; seen.add(i);
        if (!R.oneway[i] || R.cls[i] !== R.cls[e] || Math.cos(heading(i) - heading(e)) >= SAME_WAY) continue;
        const p = R._project(lng, lat, i);
        if (p.dist <= TWIN_M && (!best || p.dist < best.dist || (p.dist === best.dist && i < best.edge))) best = p;
      }
      return best;
    }
    function at(lng, lat, maxM) {
      const s = R.snap(lng, lat, maxM); if (!s) return null;
      const share = (p) => [p.edge, p.total ? p.along / p.total : 0], t = R.oneway[s.edge] ? twin(s.edge, s.lng, s.lat) : null;
      return { lng: s.lng, lat: s.lat, edges: t ? [share(s), share(t)] : [share(s)] };
    }

    function run(list, flood) {
      const shut = new Map(flood ? wet : []);
      for (const c of list) for (const [e, a] of c.edges) shut.set(e, [...(shut.get(e) || []), a]);
      const now = shut.size ? drives(shut) : base, out = { cut: 0, own: 0, late: 0, most: 0, blocks: [] }, places = new Map();
      for (let i = 0; i < n; i++) {
        if (!(now[i] > base[i] + 1e-6)) continue;
        const more = (now[i] - base[i]) / 60, cut = more === Infinity, p = P.residents[i];
        if (!cut && more > out.most) out.most = more;
        if (!cut && more < D.late_min) continue;
        out[cut ? 'cut' : 'late'] += p; if (cut && !ends(edge[i], along[i], shut).some(isFinite)) out.own += p;
        out.blocks.push({ i, more });
        const b = P.barrio[i], q = places.get(b) || { name: D.barrios[b][0], municipio: D.municipios[D.barrios[b][1]], cut: 0, late: 0, most: 0 };
        q[cut ? 'cut' : 'late'] += p; if (!cut) q.most = Math.max(q.most, more); places.set(b, q);
      }
      out.barrios = [...places.values()].sort((a, b) => b.cut - a.cut || b.late - a.late || a.name.localeCompare(b.name, 'es'));
      return out;
    }
    /** The flooded part of every road of the flood case, to draw it: [[[lat, lng], ...], ...]. */
    function floodLines() {
      const flip = ([x, y]) => [y, x];
      return [...wet].map(([e, [a, b]]) => {
        const p = R.poly(e), at = [0], mid = [];
        for (let k = 0; k + 3 < p.length; k += 2) at.push(at[at.length - 1] + Math.hypot((p[k + 2] - p[k]) * KX(p[k + 1]), (p[k + 3] - p[k + 1]) * KY));
        const total = at[at.length - 1];
        at.forEach((m, k) => { if (m > a * total && m < b * total) mid.push([p[2 * k + 1], p[2 * k]]); });
        return [flip(on(e, a)), ...mid, flip(on(e, b))];
      });
    }
    /** The point of road e at a share (0-1) of its length: [lng, lat]. */
    function on(e, share) {
      const p = R.poly(e), seg = []; let total = 0;
      for (let k = 0; k + 3 < p.length; k += 2) { const l = Math.hypot((p[k + 2] - p[k]) * KX(p[k + 1]), (p[k + 3] - p[k + 1]) * KY); seg.push(l); total += l; }
      let left = share * total, k = 0;
      while (k < seg.length - 1 && left > seg[k]) left -= seg[k++];
      const t = seg[k] ? Math.min(1, left / seg[k]) : 0;
      return [p[2 * k] + t * (p[2 * k + 2] - p[2 * k]), p[2 * k + 1] + t * (p[2 * k + 3] - p[2 * k + 1])];
    }
    const point = (i) => on(edge[i], along[i]);   // where block i joins its road
    const hospitals = D.hospitals.map(([name, e, a]) => [name, ...on(e, a / 1000)]);
    return { at, run, point, floodLines, hospitals, base, residents: P.residents };
  }
  root.Closures = { create };
})(typeof window !== 'undefined' ? window : globalThis);
