/* PR Data Observatory: the result of a workflow on the map (docs/workspace.md, "A workflow's result on the map"). Loaded by economy.js, with js/ws_flows.js,
   only when the address carries a workflow (wfo=).

   The address holds the workflow's steps, not its numbers. This file has the steps run again in the opening browser, on the published files, and adds each column
   of the result to the engine as a dataset of the 78 municipios. So a copied link, a saved map and a reload all give the same result, to anyone, and a result
   can never be older than the files it was counted from.

   What the map says about it: the name starts with "Computed from", the group is "Computed from published data (not a forecast)", and the definition names the
   workflow, its files and what a count of points can and cannot say. It is a count: the same steps on the same files give the same figures. It is not the output
   of a model (js/scenarios.js labels those "Model output (not observed data)") and not a statistic a source published. */
const FlowMap = (() => {
  const GROUP = 'Computed from published data (not a forecast)';
  /** Run the workflow of a link and add its columns to the engine. Gives their keys; throws with a sentence a person can read. */
  async function restore(token) {
    const W = Workflows.fromToken(token);
    if (!W) throw new Error(T('The link does not hold a workflow this page can read.'));
    const r = await Workflows.compute(W), V = Workflows.variables(r.table, W), day = new Date().toISOString().slice(0, 10), yr = +day.slice(0, 4);
    const keys = V.vars.map(v => {
      const key = Workflows.keyOf(token, v.id), a = EC.ids.map((id, i) => (i === EC.PR || v.by[id] == null ? null : v.by[id]));
      a[EC.PR] = a.reduce((p, x) => p + (x || 0), 0);   // a count adds up: Puerto Rico is the sum of the municipios
      E.add({ key, group: GROUP, label: T('Computed from {source}: {what}', { source: V.source || r.name, what: v.what }) + (V.filtered ? ' ' + T('(with the workflow\'s filter)') : ''), unit: '', d: 0, type: 'count', family: 'flow', island: 'sum',
        years: { [yr]: a }, ys: [yr], static: true, time: { type: 'snapshot', asOf: day }, sources: V.files.slice(), dictId: 'measures.workflow_output', flow: { name: r.name, token },
        ref: T('Computed in your browser by the workflow "{name}"', { name: r.name }),
        definition: T('Counted in your browser on {date} by the workflow "{name}", from these published files: {files}. The same steps on the same files give the same figures: it is a count, not the result of a model, not a forecast and not a statistic a source published. Only the point of each place is tested against an outline; it does not know a building\'s height, whether it flooded, or who uses it. A municipio with no such place has 0. Puerto Rico is the sum of the municipios.', { date: day, name: r.name, files: V.files.join(', ') })
          + (r.table.lost ? ' ' + Tn(r.table.lost, '{n} place that lies in no municipio is left out.', '{n} places that lie in no municipio are left out.') : '') });
      return key;
    });
    EC.flow = { token, name: r.name, keys };
    return keys;
  }
  return { restore, GROUP };
})();
