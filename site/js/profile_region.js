/* PR Data Observatory: the regional area profile (profile.html?region=ersv; docs/regions.md). Loaded by profile.html with profile.js, whose engine and helpers it uses.
   A region is a list of whole municipios (data/geo/regions.json, regions.py). Each dataset of the page gets three values: the region, the rest of Puerto Rico
   (the other municipios) and Puerto Rico, and the region's trend. How a region's value is made depends on the dataset, and the row says which:
     Σ  a count or a dollar total: the sum of its municipios, exact; its 90% margin is the square root of the summed squared margins (ACS Handbook, ch. 8);
     ⊕  a rate whose parts are published (women's labor force participation): the sum of the parts over the sum of the base, with the margin of a proportion;
     ≈  every other rate, ratio, median or level: the average of its municipios' values, an estimate (a median of medians is not the region's median), with no
        margin. Each municipio weighs what the figure is about: its land for a share of land, its households for household income, its renters for rent (BASE),
        and its residents when the figure is about residents. The same average of the 78 must give the published figure of Puerto Rico (tests).
     A figure that no sum or average of municipios can give (NONE) has no value for a region.
   A value is left out (—) when one of its municipios has none, so a region's sum is never short of a municipio.
   A legislative district (profile.html?district=rd-27; data/geo/districts.json, district_view.py; HANDOFF decision 127) is built the same way, with a weight for
   each municipio: 1 for a whole municipio, the share of its 2020 Census residents who live in the district for a split one. A sum or a pooled share with a split
   municipio is an estimate (Σ*, ⊕*), with no margin; the rest of Puerto Rico takes the other part of each split municipio. */
const ProfRegion = (() => {
  'use strict';
  // Rates whose numerator and base are datasets too, so a region's rate is pooled exactly: count / base × 100 (or × the third value) equals the published rate
  // in all 79 areas to its rounding (tests/profile_region.test.js and region_averages.test.js keep that true).
  const POOL = {
    lfpr_women: ['women_in_lf', 'women_16plus'], vacancy_pct: ['vacant_units', 'housing_units'], seasonal_pct: ['seasonal_units', 'housing_units'],
    other_vacant_pct: ['other_vacant_units', 'housing_units'], census_vacancy_pct: ['census_vacant_units', 'census_housing_units'],
    laus_unemp_rate: ['laus_unemployed', 'laus_labor_force'], gov_job_share_pct: ['qcew_gov_jobs', 'qcew_jobs'],
    acs_age_under3_pct: ['acs_age_under3', 'acs_population'], acs_age3to4_pct: ['acs_age3to4', 'acs_population'], acs_age5to17_pct: ['acs_age5to17', 'acs_population'],
    acs_age18to24_pct: ['acs_age18to24', 'acs_population'], acs_age25to44_pct: ['acs_age25to44', 'acs_population'], acs_age45to64_pct: ['acs_age45to64', 'acs_population'],
    acs_age65plus_pct: ['acs_age65plus', 'acs_population'], acs_under18_pct: ['acs_under18', 'acs_population'], acs_age18to44_pct: ['acs_age18to44', 'acs_population'],
    qcew_avg_pay: ['qcew_wages', 'qcew_jobs', 1], jobs_per_employed_resident: ['qcew_jobs', 'workers_16plus', 1], ptax_real_collection_rate: ['ptax_real_collected', 'ptax_real_billed'],
    bridges_poor_pct: ['bridges_poor', 'bridges'], ag_avg_size: ['ag_land', 'ag_farms', 1], ag_sales_per_farm: ['ag_sales', 'ag_farms', 1], bld_sfha_pct: ['bld_sfha_n', 'bld_n'],
    residents_per_unit: ['population', 'census_housing_units', 1], turnout_pct: ['ballots_cast', 'voters_registered'], walk_steep_pct: ['walk_steep_res', 'exp_walk_cur_pop'], age65_pct: ['pep_age65plus', 'population'],
    ...Object.fromEntries(['0to4', '5to17', '18to24', '25to44', '45to64', '65plus', '85plus'].map(a => [`pep_age${a}_pct`, ['pep_age' + a, 'population']])),
  };
  const MARK = { sum: 'Σ', pool: '⊕', avg: '≈', 'avg-land': '≈', 'avg-base': '≈', 'sum-split': 'Σ*', 'pool-split': '⊕*' };
  const CHANGE = { pop_change_since_2010_pct: 2010, pop_change_since_2020_pct: 2020 };   // population change: the region's population over its population in the base year (checked: equal to the published rate in all 79 areas)
  // shares, densities and levels of land: weighted by land area
  const LAND = /^(epa_(naa_.+|303d)_pct|street_intersection_density|landslides_maria_km2|wetland_pct|ls_(land|cls)_.+_pct|veg_(sparse_pct|dense_pct|ndvi_med)|ntl_(radiance|poor_pct)|bld_(roof_pct|per_km2)|(heat|night)_(hot_land_pct|lst_med)|lcc?_.+_pct|ch_land_pct|fire_per100km2|drought_(weeks|area_pct)|slope_.+)$/;
  const RES2020 = /^(ls_res_.+_pct|cut_.+_pct|(heat|night)_res_hot_pct|veg_res_sparse_pct|traffic_vkt_pc)$/;   // shares of the 2020 census residents
  // what else a figure is about: the dataset whose count weighs each municipio (renters and owners: the households that rent or own; trees: the land under trees)
  const BASE = {};
  for (const [b, keys] of Object.entries({
    households: 'median_hh_income max_affordable_loan affordability_ratio no_vehicle_hh_pct hh_income_75k_plus_pct acs_living_alone_pct acs_pan_hh_pct acs_family_households_pct owner_occupied_pct internet_subscription_pct no_internet_pct avg_household_size gini en_bill250_pct chas_severe_pct',
    renters: 'renter_cost_burden_pct renter_severe_burden_pct median_gross_rent median_renter_income rental_vacancy_pct gross_rent_change_pct',
    owners: 'median_owner_income median_home_value homeowner_vacancy_pct owner_cost_burden_pct median_owner_costs_no_mortgage median_owner_costs_mortgage',
    housing_units: 'apartments_5plus_pct detached_house_pct mobile_home_pct median_year_built',
    workers_16plus: 'commute_transit_pct commute_walk_pct commute_drive_alone_pct commute_45plus_pct work_from_home_pct self_employed_pct gov_worker_pct nonprofit_worker_pct work_elsewhere_pct',
    women_in_lf: 'unemp_women', ag_farms: 'ag_operator_age', sch_teachers: 'sch_ptr', sch_open: 'crdc_no_counselor_pct crdc_nurse_pct', acs_age5to17: 'acs_private_k12_pct',
    sch_enroll: 'crdc_absent_pct crece_math_pct crece_english_pct crece_spanish_pct crece_science_pct prof_math_pct prof_read_pct fx_students_flood_pct fx_students_slr_pct',
    bld_n: 'bld_ml_pct bld_area_med', bb_locations: 'bb_underserved_pct bb_unserved_pct bb_served_pct bb_fiber_pct', medicare_benes: 'medicare_disabled_pct medicare_ma_pct opioid_rx_rate',
    traffic_main_km: 'fx_road_slr_pct fx_road_flood_pct fx_road_ls_pct traffic_poor_pct', traffic_vkt: 'crash_per_vkm traffic_truck_pct', hmda_loans: 'hmda_denial_pct', ptax_real_taxable_value: 'ptax_real_rate ptax_real_cae', ptax_personal_taxable_value: 'ptax_personal_rate',
    trees: 'tcl_year_pct th_lost_pct th_lost_m',
  })) for (const k of keys.split(' ')) BASE[k] = b;
  // No sum or average of municipios gives the region's figure. First, counts that hold one thing in several municipios (a water system, a historic district, a day with
  // sargassum risk on two coasts), so a sum counts it more than once. Then a highest value or tenth, a number of different things, a yes or no, a rank or a score, an index of how jobs are spread, and rates whose
  // base is not published by municipio: the same average of the 78 is far from the published figure of Puerto Rico.
  const NONE = new Set(('water_systems water_health_vio water_priority water_nonprasa nrhp_places sarg_days_high sarg_days_mh '
    + 'traffic_max_aadt ch_species industry_hhi sarg_share_high sarg_coast_mh_now en_ami_pct crdc_students_counselor opioid_rx_long_acting_pct walk_climb_med heat_lst_p90 night_lst_p90 drought_severe_weeks fx_ls_pct fx_flood_pct fx_slr_pct deaths_overdose_rate '
    + 'uber_listed hpsa_pc_score hpsa_dh_score hpsa_mh_score svi_overall svi_socioeconomic svi_household svi_housing_transport').split(' '));
  const snapOf = (key) => { const A = typeof Core !== 'undefined' && Core.adapters; return A && A.SNAPSHOT_FIELDS ? A.SNAPSHOT_FIELDS.find(f => f.key === key) : null; };

  /** The value of one dataset in year y for the municipios `ids` (indexes of the engine), and how it was made. W: { pop (residents of year y), field(i, name) (a value of
      municipalities.json) }. A field of municipalities.json follows the rule its island figure uses (adapters.js SNAPSHOT_FIELDS): a ratio of two fields is pooled, an
      average uses the same weight (land or 2020 residents). wt(i): the part of municipio i that counts (a legislative district's share of its residents; 1 by
      default); with a part below 1, a sum or a pooled share is an estimate and has no margin. */
  function agg(X, v, ids, y, W = {}, wt = () => 1) {
    const L0 = { key: v.key, norm: 'value' }, field = W.field || (() => null), sumOf = (f) => ids.reduce((t, i) => t + f(i) * wt(i), 0), split = ids.some(i => wt(i) < 1);
    if (NONE.has(v.key)) return null;
    if (POOL[v.key]) {
      const [nk, dk, by = 100] = POOL[v.key]; if (!X.V[nk] || !X.V[dk]) return null;   // its parts are still loading
      const n = X.calc({ key: nk, norm: 'value' }, y), d = X.calc({ key: dk, norm: 'value' }, y), nm = X.moe({ key: nk, norm: 'value' }, y), dm = X.moe({ key: dk, norm: 'value' }, y);
      if (!n || !d || ids.some(i => n[i] == null || d[i] == null)) return null;
      const N = sumOf(i => n[i]), Dn = sumOf(i => d[i]); if (!Dn) return null;
      const Nm = nm ? Math.sqrt(sumOf(i => (nm[i] || 0) ** 2)) : null, Dm = dm ? Math.sqrt(sumOf(i => (dm[i] || 0) ** 2)) : null, p = N / Dn;
      let u = Nm != null && Dm != null ? Nm ** 2 - p * p * Dm ** 2 : null; if (u != null && u < 0) u = Nm ** 2 + p * p * Dm ** 2;
      return { value: by * p, moe: u != null && !split ? by * Math.sqrt(u) / Dn : null, how: split ? 'pool-split' : 'pool' };
    }
    if (CHANGE[v.key] && X.V.population) {
      const now = X.calc({ key: 'population', norm: 'value' }, y), base = X.calc({ key: 'population', norm: 'value' }, CHANGE[v.key]);
      if (!now || !base || ids.some(i => now[i] == null || !base[i])) return null;
      return { value: 100 * (sumOf(i => now[i]) / sumOf(i => base[i]) - 1), moe: null, how: split ? 'pool-split' : 'pool' };
    }
    const snap = snapOf(v.key);
    if (snap && snap.island && snap.island.ratio) {
      const [nf, df] = snap.island.ratio; if (ids.some(i => field(i, nf) == null || field(i, df) == null)) return null;
      const Dn = sumOf(i => field(i, df)); return Dn ? { value: 100 * sumOf(i => field(i, nf)) / Dn, moe: null, how: split ? 'pool-split' : 'pool' } : null;
    }
    const a = X.calc(L0, y); if (!a || ids.some(i => a[i] == null || !isFinite(a[i]))) return null;
    if (v.type === 'count' || v.type === 'total$') {
      const m = X.moe(L0, y);
      if (split) return { value: sumOf(i => a[i]), moe: null, how: 'sum-split' };
      return { value: sumOf(i => a[i]), moe: m && ids.every(i => m[i] != null) ? Math.sqrt(sumOf(i => m[i] ** 2)) : null, how: 'sum' };
    }
    const byPlan = snap && snap.island && snap.island.mean === 'landuse_km2', byLand = byPlan || LAND.test(v.key);   // byPlan: the land the land use plan classifies, without water and roads
    const planned = (i) => { const a = field(i, 'landuse_km2'); return a ? Object.values(a).reduce((t, x) => t + (x || 0), 0) : null; };
    const mean = snap && snap.island && snap.island.mean, base = !byLand && !mean && BASE[v.key];
    const near = (k) => { const b = X.V[k]; return b ? X.calc({ key: k, norm: 'value' }, b.static && b.ys ? b.ys[b.ys.length - 1] : X.resolve ? X.resolve(k, y).y : y) : null; };   // the base in the year nearest to y
    let wf;
    if (base === 'trees') { const t = near('lc_trees_pct'); wf = (i) => t && t[i] != null ? X.geo.area[i] * t[i] : null; }
    else if (base === 'renters' || base === 'owners') { const h = near('households'), o = near('owner_occupied_pct'); wf = (i) => h && o && h[i] != null && o[i] != null ? h[i] * (base === 'owners' ? o[i] : 100 - o[i]) : null; }
    else if (base) { const b = near(base); wf = (i) => b ? b[i] : null; }
    else wf = byPlan ? planned : byLand ? (i) => X.geo.area[i] : mean || RES2020.test(v.key) ? (i) => field(i, mean || 'population_2020') : (i) => (W.pop || [])[i];
    if (ids.some(i => !(base ? wf(i) != null && wf(i) >= 0 : wf(i) > 0))) return null;   // a municipio can have none of the base (no farms), not an unknown one
    const w = sumOf(wf); if (!w) return null;
    return { value: sumOf(i => a[i] * wf(i)) / w, moe: null, how: byLand ? 'avg-land' : base ? 'avg-base' : 'avg' };
  }
  agg.NONE = NONE;   // read by the map by region (core/mapby.js), which adds up the counts itself

  /** One row: the region, the rest of Puerto Rico and Puerto Rico in the dataset's latest year, and the region's trend. */
  function rowOf(X, v, M, rest, popOf, wIn, wOut, year) {
    const raw = X.values(v.key, year == null ? {} : { year }); if (!raw) return null;
    if (year != null && raw.year !== year) return { off: true, v };   // the page's year (profile.js, ?y=): a dataset with no figure for it is counted in the note, never shown with another year's value
    const y = raw.year, L0 = { key: v.key, norm: 'value' }, r = agg(X, v, M, y, popOf(y), wIn); if (!r) return null;
    const o = rest.length ? agg(X, v, rest, y, popOf(y), wOut) : null, prv = raw.values[X.geo.pr];
    const trend = v.static ? null : v.ys.slice(-15).map(yy => { const a = agg(X, v, M, yy, popOf(yy), wIn); return a ? [yy, a.value] : null; }).filter(Boolean);
    return { v, L: L0, L0, y, chip: X.chip(L0, { y, exact: true }), r, o, prv, trend };
  }

  /** The part of municipio i that is in the place, and the part that is in the rest of Puerto Rico. M: the place's municipios (indexes); w: their parts, for a
      legislative district (a region's municipios are whole: 1 in the region, 0 in the rest). */
  function weights(M, w) {
    const part = new Map(M.map((i, k) => [i, w ? w[k] : 1]));
    return { wIn: (i) => (part.has(i) ? part.get(i) : 1), wOut: (i) => 1 - (part.get(i) || 0) };
  }

  const HOW = () => ({ sum: T('Sum of its municipios (exact)'), pool: T('Pooled: the sum of the parts over the sum of the base (exact)'), avg: T('Average of its municipios weighted by residents (estimate)'), 'avg-land': T('Average of its municipios weighted by land area (estimate)'),
    'avg-base': T('Average of its municipios weighted by what the figure is about: households, renters, workers, students, buildings… (estimate)'),
    'sum-split': T('Sum of its municipios, a split municipio counted by its share of residents in the district (estimate)'), 'pool-split': T('Pooled, a split municipio counted by its share of residents in the district (estimate)') });

  function render(reg, ctx) {
    const { X, prIdx, P, dname, spark, lang } = ctx, name = reg.name[lang] || reg.name.en;
    const dist = !!reg.w, { wIn, wOut } = weights(reg.ids.map(g => X.geo.ids.indexOf(g)), reg.w);   // reg.w: a legislative district's share of each municipio's residents
    const M = reg.ids.map(g => X.geo.ids.indexOf(g)).filter(i => i >= 0 && i < prIdx), inM = new Set(M), rest = X.geo.ids.slice(0, prIdx).map((_, i) => i).filter(i => wOut(i) > 0);
    const popAll = {}, popOf = (y) => popAll[y] !== undefined ? popAll[y] : (popAll[y] = { pop: X.V.population ? X.calc({ key: 'population', norm: 'value' }, X.resolve('population', y).y) : null, field: (i, f) => { const m = P.muni[X.geo.names[i]]; return m && m[f] != null ? m[f] : null; } });
    document.title = T(dist ? '{name} · District profile · PR Data Observatory' : '{name} · Regional profile · PR Data Observatory', { name });
    $('#pTitle').textContent = name;
    const pop20 = M.reduce((t, i) => t + ((P.muni[X.geo.names[i]] || {}).population_2020 || 0), 0), land = M.reduce((t, i) => t + ((P.muni[X.geo.names[i]] || {}).land_km2 || 0), 0);
    $('#pLede').textContent = dist ? (reg.where   // a representative district's places (district_view.py): "San Juan: Santurce, …" or "Coamo, Aibonito, …"
      ? T('{pop} residents (Census 2020) in {where} · districts of the plan of {plan}', { pop: fmt(reg.pop), where: reg.where[lang] || reg.where.en, plan: reg.plan })
      : T('{pop} residents (Census 2020) in {n} municipios, whole or in part · districts of the plan of {plan}', { pop: fmt(reg.pop), n: M.length, plan: reg.plan }))
      : T('Region of {n} municipios · {pop} residents (Census 2020) · {area} km² of land · {source}', { n: M.length, pop: fmt(pop20), area: fmt(land), source: reg.source[lang] || reg.source.en });
    if ($('#pCmp')) $('#pCmp').hidden = true;   // the comparison is of municipalities: a region is not one
    $('#pMap').href = reg.kind === 'custom' ? 'index.html' : dist ? 'index.html#l=districts&rg=' + encodeURIComponent(reg.id) : 'index.html#rg=' + encodeURIComponent(reg.id);   // a region of the visitor's own has no map view of its own
    const fills = X.geo.names.slice(0, prIdx).map((_, k) => inM.has(k) ? (wIn(k) < 1 ? '#8CC3DD' : '#205D7B') : '#E6E6E6');
    P.paths = P.paths || Core.minimap.project(P.fc, X.geo.names.slice(0, prIdx), 600);
    $('#pMapFig').innerHTML = Core.minimap.svg(P.paths, fills, { label: T('Map of Puerto Rico with the municipios of {name} marked', { name }), strong: inM, titles: X.geo.names.slice(0, prIdx) })
      + `<div class="mm-legend">${dist ? `<span><i style="background:#205D7B"></i>${esc(T('Whole municipio in the district'))}</span>${M.some(i => wIn(i) < 1) ? `<span><i style="background:#8CC3DD"></i>${esc(T('Part of the municipio in the district'))}</span>` : ''}` : `<span><i style="background:#205D7B"></i>${esc(name)}</span>`}<span><i style="background:#E6E6E6"></i>${esc(T('Rest of Puerto Rico'))}</span></div>`;
    const share = (i) => (dist && wIn(i) < 1 ? ` <small>${esc(T('{share}% of its residents', { share: fmt(100 * wIn(i), 1) }))}</small>` : '');
    $('#pPeers').innerHTML = `<h2>${esc(T('Its municipios'))}</h2><ol>${M.slice().sort((a, b) => X.geo.names[a].localeCompare(X.geo.names[b], 'es')).map(i => `<li><a href="profile.html?area=${X.geo.ids[i]}${ctx.year == null ? '' : '&y=' + ctx.year}">${esc(X.geo.names[i])}</a>${share(i)}</li>`).join('')}</ol>`;
    const made = X.list().map(v => rowOf(X, v, M, rest, popOf, wIn, wOut, ctx.year)).filter(Boolean), rows = made.filter(r => !r.off);
    P.rows = rows; P.off = made.length - rows.length; if (ctx.yearMenu) ctx.yearMenu();
    const byDom = new Map(); rows.forEach(r => { r.dom = P.parent.get(P.domainOf.get(X.dictId(r.v.key))) || 'other'; if (!byDom.has(r.dom)) byDom.set(r.dom, []); byDom.get(r.dom).push(r); });
    const all = [...P.domains.map(d => d.id).filter(id => byDom.has(id)), ...[...byDom.keys()].filter(k => !P.domains.some(d => d.id === k))], order = P.complete ? all : all.slice(0, 1);
    const val = (x, L) => x ? `${esc(X.fmt(L, x.value))}${x.moe != null ? ` <small class="moe">± ${esc(X.fmt(L, x.moe))}</small>` : ''}` : '—';
    const how = HOW(), cols = [[name, 1], [T('Rest of Puerto Rico'), 1], [T('Puerto Rico'), 1], [T('Trend')]];
    const cell = (r) => `<tr><th scope="row">${esc(T(r.v.label))}<small>${esc(r.chip)}</small></th><td class="num"><span class="rg-mark" title="${esc(how[r.r.how])}">${MARK[r.r.how]}</span> ${val(r.r, r.L0)}</td><td class="num">${val(r.o, r.L0)}</td><td class="num">${r.prv == null ? '—' : esc(X.fmt(r.L0, r.prv))}</td><td>${spark(r.trend, r.L0)}</td></tr>`;
    $('#pSections').innerHTML = order.map(id => {
      const rs = byDom.get(id), groups = new Map(); rs.forEach(r => { const g = r.v.group; if (!groups.has(g)) groups.set(g, []); groups.get(g).push(r); });
      return `<section class="d-block pf-sec" id="dom-${esc(id)}" aria-labelledby="h-${esc(id)}"><h2 id="h-${esc(id)}">${esc(dname(id))} <small>${esc(Tn(rs.length, '{n} dataset', '{n} datasets'))}</small></h2>
        <div class="tbl-wrap" tabindex="0" role="region" aria-label="${esc(T('{field}: datasets for {name}, scrollable', { field: dname(id), name }))}"><table class="pt pf-tbl">${ctx.head(cols)}
        ${[...groups].map(([g, gr]) => `<tbody>${ctx.groupRow(g, cols)}${gr.map(cell).join('')}</tbody>`).join('')}</table></div></section>`;
    }).join('') + (P.complete ? '' : `<p class="note pf-wait" role="status">${esc(T('Loading the other fields…'))}</p>`);
    $('#profNav').innerHTML = `<h2 class="side-h">${esc(T('On this page'))}</h2>` + order.map(id => `<a href="#dom-${esc(id)}">${esc(dname(id))} <small>${byDom.get(id).length}</small></a>`).join('');
    const left = X.list().length - made.length;
    $('#pNote').textContent = [P.notice || '', ctx.yearNote ? ctx.yearNote() : '', dist ? T('Each value of the district is built from its municipios. A whole municipio counts in full. A municipio split between districts counts by the share of its 2020 Census residents who live in the district: Σ* a count or total and ⊕* a pooled share with a split municipio are estimates, with no margin of error, because the people and things counted are not spread like the residents. Σ, ⊕ and ≈ mean what they mean for a region. The rest of Puerto Rico takes the other part of each split municipio.') : T('Each value of the region is built from its municipios: Σ a count or total, added up (exact, with its margin of error); ⊕ a rate whose parts are published, pooled (exact); ≈ any other rate, median or level, the average of its municipios weighted by residents, by land area for a share of land, or by what the figure is about, such as households or renters (an estimate: the average of municipio medians is not the region\'s median). The rest of Puerto Rico is built the same way from the other municipios.'),
      P.complete && left ? Tn(left, '{n} dataset is left out: it has no value for one or more of these municipios, or no sum or average of municipios gives it.', '{n} datasets are left out: they have no value for one or more of these municipios, or no sum or average of municipios gives them.') : ''].filter(Boolean).join(' ');
  }

  function csv(reg, ctx) {
    const { X, P, dname, lang } = ctx, name = reg.name[lang] || reg.name.en;
    const head = [T('Field'), T('Group'), T('Dataset'), T('Year'), name, T('Margin of error'), T('Method'), T('Rest of Puerto Rico'), T('Puerto Rico')];
    const how = HOW();
    const rows = P.rows.map(r => [dname(r.dom), T(r.v.group), T(r.v.label), r.chip, r.r.value, r.r.moe, how[r.r.how], r.o ? r.o.value : null, r.prv]);
    saveFile({ name: (reg.w ? `pr_district_profile_${reg.id}` : `pr_region_profile_${reg.id}`) + (ctx.year == null ? '' : '_' + ctx.year) + '.csv', rows: [head, ...rows], from: X.from(P.rows.map(r => r.v.key)), blank: X.blanks(P.rows.map(r => r.v.key)) });
  }

  if (typeof module === 'object' && module.exports) module.exports = { agg, weights, POOL, CHANGE, LAND, BASE, NONE };
  return { agg, rowOf, render, csv, POOL, MARK, HOW };
})();
