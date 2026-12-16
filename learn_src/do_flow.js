// The values and the right answers of lesson D3 of the Learn page, "Steps that give a result" (docs/learn.md, "Lessons you do"; HANDOFF decision 138).
// learn.py runs this with Node and reads the JSON it prints:
//   node learn_src/do_flow.js <site dir> <the registry's figures.flow, as JSON>
// Every number comes from the Workflows page's own code (site/js/ws_flows.js), run here on the published files: the lesson and the page cannot disagree.
// The page is given a list of files that holds only what the lesson uses, not data/registry.json, which an automated rebuild also writes.
'use strict';
const fs = require('fs'), path = require('path'), vm = require('vm');
const site = path.resolve(process.argv[2]), R = JSON.parse(process.argv[3]);
const need = (ok, what) => { if (!ok) throw new Error('lesson D3: ' + what); };
const distinct = (a, what) => { need(new Set(a).size === a.length, `the choices of "${what}" are not all different (${a.join(', ')})`); return a; };
const SRC = 'public_schools.geojson';

// the page's script on a page that is only its one element: nothing is drawn for anyone, and the steps run as they do for a visitor
function workflows() {
  const held = {}, el = { innerHTML: '', value: '', addEventListener() {} }, list = [{ file: SRC, title: 'Public schools, points', records: 1 }, { file: 'flood.geojson', title: 'Flood zones' }];
  const read = (f) => held[f] || (held[f] = JSON.parse(fs.readFileSync(path.join(site, 'data', f), 'utf8')));
  const ctx = {
    console, T: (s) => s, Tn: (n, one, other) => (n === 1 ? one : other), fmt: String, esc: String, norm: (s) => String(s).toLowerCase(), I18N: { lang: 'en' }, location: { hash: '' }, addEventListener() {},
    localStorage: { getItem: () => null, setItem() {} }, document: { readyState: 'complete', addEventListener() {}, getElementById: () => el },
    fetchJson: async (u) => { const f = u.replace(/^data\//, ''); return f === 'registry.json' ? { files: list } : read(f); },
  };
  ctx.window = ctx; vm.createContext(ctx);
  vm.runInContext(fs.readFileSync(path.join(site, 'js', 'ws_flows.js'), 'utf8'), ctx);
  return { W: ctx.window.Workflows, read };
}

async function main() {
  const { W, read } = workflows(), S = W.state;
  for (let i = 0; i < 50 && !S.areas.length; i++) await new Promise(r => setImmediate(r));   // the page reads its list of files first
  need(S.sources.length === 1 && S.areas.length > 1, 'the Workflows page did not start');
  const name = Object.fromEntries(read('municipios.geojson').features.map(f => [f.properties.GEOID, f.properties.municipality]));
  const run = async (steps) => { S.W = { steps }; await W.run(); return S.results; };
  const source = { op: 'source', ref: SRC }, within = (area) => ({ op: 'within', area }), group = { op: 'group', sum: '' }, output = { op: 'output', name: 'x' };
  const rank = (t) => Object.entries(t.by).sort((p, q) => q[1].n_in - p[1].n_in || q[1].n - p[1].n || (name[p[0]] < name[q[0]] ? -1 : 1)).map(([id, o]) => [name[id], o.n, o.n_in]);

  // the figure: every setting of the second and of the third step, with what each step gives
  const states = {};
  for (const size of R.sizes) for (const area of R.areas) {
    const r = await run([source, { op: 'filter', field: 'students', cmp: '>', value: String(size) }, within(area), group, output]), bad = r.find(x => x.error);
    need(!bad && r.length === 5 && r[4].out, `the list of steps does not run (${bad && bad.error})`);
    const t = r[3].table; need(!t.lost && r[3].tot.n === r[1].rows.length, 'a school in no municipio was left out: the lesson says nothing about it');
    states[size + ' ' + area] = { all: r[0].rows.length, kept: r[1].rows.length, inside: r[3].tot.n_in, municipios: Object.keys(t.by).length, top: rank(t).slice(0, R.top) };
  }
  const at = (s, a) => states[s + ' ' + a], [near, wide] = R.areas, start = { size: R.start, area: near }, s0 = at(R.start, near);
  // a change in the second step reaches every step after it and none before: what the first question asks
  const other = R.sizes.map(s => at(s, near)).filter(s => s !== s0);
  need(other.every(s => s.all === s0.all && s.kept !== s0.kept && s.inside !== s0.inside && s.municipios !== s0.municipios), 'a change in the second step no longer changes every step after it');
  // the challenge: first fewer than half of the schools stay on the list, then more lie inside with the same list
  const few = R.sizes.filter(s => at(s, near).kept * 2 < at(s, near).all);
  need(few.length && !few.includes(R.start) && few.every(s => at(s, wide).inside > at(s, near).inside && at(s, wide).kept === at(s, near).kept), 'a goal of the challenge cannot be reached, or is reached before the visitor does anything');

  // on the real page: the example "Public schools in the 1% flood zone", as it opens. The municipio asked about is the second of its table
  const ex = W._test.EXAMPLES().find(x => x.id === 'schools'); need(ex, 'the Workflows page has no schools example');
  const er = await run(JSON.parse(JSON.stringify(ex.steps))), table = rank(er.find(x => x.table).table), [b1, b, b3] = table;
  need(er.every(x => !x.error) && b1[2] > b[2] && b[2] > b3[2], 'the first rows of the schools example are tied');

  // practice: of every order of the four steps, one gives a table that says how many lie inside
  const steps = { source, within: within(near), group, output }, keys = Object.keys(steps);
  const orders = (a) => (a.length < 2 ? [a] : a.flatMap((x, i) => orders(a.filter((_, j) => j !== i)).map(o => [x, ...o]))), good = [];
  for (const o of orders(keys)) { const r = await run(o.map(k => steps[k])), l = r[r.length - 1]; if (r.length === o.length && l.out && l.out.marked) good.push(o); }
  need(good.length === 1, `${good.length} orders of the steps give the table, one expected`);
  const mixed = ['group', 'output', 'source', 'within']; need(mixed.every((k, i) => k !== good[0][i]), 'a step of the first practice question starts in its place');

  return { workflow: {
    sizes: R.sizes, areas: R.areas, pct: [1, 0.2], states, start, half: s0.all / 2,
    guess: { answer: 'after' },
    back: { municipality: b[0], all: b[1], first: b1[0], answer: b[2], options: distinct([b3[2], b[2], b1[2], b[1]].sort((p, q) => p - q), 'On the Workflows page') },
    practice: { order: { start: mixed, answer: good[0] }, can: { answer: { libraries: 'yes', historic: 'yes', distance: 'no', flooded: 'no' } } },
  } };
}
main().then(o => process.stdout.write(JSON.stringify(o)), e => { process.stderr.write(e.stack || String(e)); process.exit(1); });
