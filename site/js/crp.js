// Join only actions from the community's own plan. Load on demand.
(() => {
  const box = document.getElementById('crp'), body = document.getElementById('crpBody');
  const lang = I18N.lang === 'es' ? 'es' : 'en';
  const t = (es, en) => lang === 'es' ? es : en;
  const find = id => body.querySelector('#' + id);
  const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const key = c => c.geoid + ':' + c.comunidad;
  const unique = a => [...new Set(a)].sort((a,b) => a.localeCompare(b,lang));
  let loading = false;
  async function open() {
    if (!box.open || loading) return;
    loading = true;
    body.textContent = t('Cargando planes…','Loading plans…');
    try {
      const [,doc,geo] = await Promise.all([W.coreP, fetchJson('data/plan_items.json'), fetchJson('data/wcrp_poligonos.geojson')]);
      render(doc,geo);
    } catch (error) {
      console.error(error);
      loading = false;
      body.textContent = t('Cierre y vuelva a abrir para reintentar.', 'Close and reopen to retry.');
    }
  }
  box.addEventListener('toggle',open);
  open();

  function download(name, rows, ids) {
    return saveFile({
      name: name + '.csv', rows: rows,
      from: ['wcrp.geojson', 'wcrp_poligonos.geojson', ...ids],
      note: t('Datos de planificación. Ejecución y fondos pendientes de validación.', 'Planning data. Implementation and funding await validation.')
    }).catch(() => {
      find('crpCount').textContent = t('No se pudo descargar. Inténtelo de nuevo.', 'Download failed. Please retry.');
    });
  }

  const measures = [
    ['poverty_pct',t('Población bajo el nivel de pobreza','People below poverty level')],
    ['acs_age65plus_pct',t('Población de 65 años o más','People aged 65+')],
    ['vacancy_pct',t('Viviendas vacantes','Vacant housing units')],
    ['unemployment_rate_pct',t('Tasa de desempleo','Unemployment rate')],
    ['acs_disability_pct',t('Población con discapacidad','People with disabilities')],
    ['acs_uninsured_pct',t('Población sin seguro médico','People without health insurance')],
    ['no_vehicle_hh_pct',t('Hogares sin vehículo','Households without a vehicle')],
    ['internet_subscription_pct',t('Hogares con suscripción a internet','Households with an internet subscription')]
  ];
  let census;
  async function indicators(panel, codes) {
    if (!codes.length) {
      panel.textContent=t('Sin enlace geográfico a un barrio en el catálogo.','No barrio match in the catalog.');
      return;
    }
    panel.textContent=t('Cargando indicadores…','Loading indicators…');
    try {
      const [acs,areas] = await Promise.all([census ||= fetchJson('data/acs_barrio.json'),geo()]);
      if (!panel.isConnected) return;
      const names = new Map(areas.features.map(({properties:p})=>[p.geoid,p.barrio+' · '+p.municipality]));
      const years = acs.windows.slice().sort((a,b)=>a-b);
      const first=years[0], last=years[years.length-1];
      const fmt = n=>n.toLocaleString(lang==='es'?'es-PR':'en-US',{minimumFractionDigits:1,maximumFractionDigits:2});
      const weak = (v,m)=>Number.isFinite(v) && (v===100 ? !(m>0) : m>0 && m>Math.abs(v)/2);   // the rule of chat.js (chUnreliable, chWhole)
      const tag = s=>`<small>${s}</small>`;
      const cell = (v,m)=>Number.isFinite(v)?fmt(v)+'%'+(Number.isFinite(m)?' ± '+fmt(m):'')+(weak(v,m)?tag(t('poco confiable','unreliable')):''):'—';
      const shared = Math.max(0,5-(last-first))/5;   // years the two periods share: the Census Bureau's test for overlapping estimates
      const unclear = (d,a,b)=>!(a>=0 && b>=0) || Math.abs(d)<=Math.sqrt((1-shared)*(a*a+b*b));
      panel.innerHTML=`<h4>${t('Indicadores del barrio','Barrio indicators')}</h4>
        <label>${t('Barrio de referencia','Reference barrio')}<select>${codes.map(id=>`<option value="${esc(id)}">${esc(names.get(id)||id)}</option>`).join('')}</select></label>
        <p>${t('Los valores cubren el barrio completo. Se muestra por separado cada barrio que abarca más del 1% del polígono comunitario aproximado.','Values cover the entire barrio. Each barrio covering more than 1% of the approximate community outline is shown separately.')}</p>
        <div class="crp-scroll" tabindex="0"><table><caption>${t('Estimación ± margen de error disponible (puntos porcentuales)','Estimate ± available margin of error (percentage points)')}</caption>
        <thead><tr><th scope="col">${t('Indicador','Indicator')}</th><th scope="col">${first-4}–${first}</th><th scope="col">${last-4}–${last}</th><th scope="col">${t('Cambio','Change')} (pp)</th></tr></thead><tbody></tbody></table></div>
        <p>${t('Fuente: Oficina del Censo de EE. UU., ACS de cinco años. Los períodos se solapan. Las diferencias son descriptivas. No establecen una línea base del plan ni miden el impacto del programa. — indica un dato ausente.','Source: U.S. Census Bureau, five-year ACS. The periods overlap. Differences are descriptive. They do not establish a plan baseline or measure program impact. — indicates missing data.')}</p>
        <p>${t('Poco confiable: el margen de error es mayor que la mitad del estimado, o el estimado es exactamente 100% sin margen. Sin cambio claro: la diferencia no supera el margen de error, al 90% de confianza.','Unreliable: the margin of error is larger than half the estimate, or the estimate is exactly 100% with no margin. No clear change: the difference is within the margin of error, at 90% confidence.')}</p>`;
      const selector=panel.querySelector('select');
      function draw() {
        const i=acs.geo.ids.indexOf(selector.value);
        panel.querySelector('tbody').innerHTML=measures.map(([k,label])=>{
          const series=acs.vars.find(v=>v.key===k);
          const a=series?.years[first]?.[i], b=series?.years[last]?.[i];
          const delta=Number.isFinite(a)&&Number.isFinite(b)?Math.round((b-a)*100)/100:null;
          const ma=series?.moe?.[first]?.[i], mb=series?.moe?.[last]?.[i];
          return `<tr><th scope="row">${label}</th><td>${cell(a,ma)}</td><td>${cell(b,mb)}</td><td>${delta===null?'—':(delta>0?'+':'')+fmt(delta||0)+(unclear(delta,ma,mb)?tag(t('sin cambio claro','no clear change')):'')}</td></tr>`;
        }).join('');
      }
      selector.onchange=draw;
      draw();
    } catch {
      census=null;
      panel.innerHTML=`<button type="button">${t('Reintentar carga de indicadores','Retry loading indicators')}</button>`;
      panel.querySelector('button').onclick=()=>indicators(panel,codes);
    }
  }

  function render(doc,geo) {
    const outlines = new Map(geo.features.map(f => [key(f.properties),f.properties]));
    const communities = W.comm.features.map(f => f.properties);
    const plans = new Map(doc.plans.filter(p => p.kind === 'community_resilience').map(p => [p.id,p]));
    const owners = new Map();
    const profiles = communities.map(c => {
      const ids = doc.by_wcrp_community.find(b => b.municipio === c.geoid && b.comunidad === c.comunidad)?.plans.filter(id => plans.has(id)) || [];
      ids.forEach(id => owners.set(id,c));
      return {c,ids,g:outlines.get(key(c))};
    });
    const rows = doc.items.filter(r => owners.has(r.plan));
    const domains = {
      environment:t('Ambiente','Environment'), hazards:t('Amenazas','Hazards'), education:t('Educación','Education'),
      communities:t('Comunidad','Community'), housing:t('Vivienda','Housing'), economy:t('Economía','Economy'),
      infrastructure:t('Infraestructura','Infrastructure'), 'infrastructure.mobility':t('Movilidad','Mobility'),
      'infrastructure.energy':t('Energía','Energy'), health:t('Salud','Health')
    };
    const status = r => doc.vocab.statuses[r.status][lang];
    const opts = (list,label = x => x) => list.map(x => `<option value="${esc(x)}">${esc(label(x))}</option>`).join('');
    const all = `<option value="">${t('Todos','All')}</option>`, allF = `<option value="">${t('Todas','All')}</option>`;   // Comunidad is feminine
    body.innerHTML = `
      <p>${t('Catálogo de acciones','Action catalog')} · ${esc(doc.built)} · <b>${owners.size} CRP</b> · ${rows.length} ${t('acciones','actions')}</p>
      <p>${t('Los planes describen intenciones. La ejecución y los fondos quedan por verificar. Las extracciones con IA pendientes de revisión humana se cotejaron automáticamente con la página citada.','Plans describe intentions. Implementation and funding remain unverified. AI extractions awaiting human review were checked automatically against the cited page.')}</p>
      <p>${t('Seleccione una comunidad para abrir su perfil o consulte','Select a community to open its profile or explore')} <a href="?lang=${lang}&amp;community=72069%3APunta%20Santiago#crp">Punta Santiago ↗</a></p>
      <div class="crp-grid">
        <label>${t('Municipio','Municipality')}<select id="crpM">${all}${opts(unique(communities.map(c=>c.municipio)))}</select></label>
        <label>${t('Comunidad','Community')}<select id="crpC"></select></label>
        <label>${t('Tema','Topic')}<select id="crpD">${all}${opts(unique(rows.flatMap(r=>r.domains)),x=>domains[x]||x)}</select></label>
        <label>${t('Según el plan','In the plan')}<select id="crpS">${all}${opts(unique(rows.map(r=>r.status)),x=>doc.vocab.statuses[x][lang])}</select></label>
      </div>
      <div class="crp-tools"><label>${t('Buscar en acciones','Search actions')} <input id="crpQ" type="search"></label>
      <button id="crpReset">${t('Limpiar filtros','Clear filters')}</button></div>
      <div id="crpProfile"></div>
      <div class="crp-tools"><strong id="crpCount" role="status"></strong>
      <button id="crpExport">${t('Seguimiento filtrado','Filtered tracker')} CSV</button>
      <button id="crpInventory">${t('Inventario completo','Full inventory')} CSV</button></div>
      <p>${t('El inventario incluye todas las comunidades geográficas. Los campos de seguimiento se dejan en blanco para validación. No sume costos de distintos planes.','The inventory includes all geographic communities. Tracking fields are blank for validation. Do not add costs across plans.')}</p>
      <div id="crpList"></div><button id="crpMore">${t('Ver más','Show more')}</button>`;
    const m=find('crpM'), csel=find('crpC'), d=find('crpD'), s=find('crpS'), q=find('crpQ');
    let filtered, limit;
    function options() {
      csel.innerHTML = allF + opts(communities.filter(c=>!m.value || c.municipio===m.value).map(key), x=>x.split(':').slice(1).join(':'));
      refresh();
    }
    let lastProfile;
    function refresh() {
      const selected = profiles.filter(({c})=>(!m.value || m.value===c.municipio) && (!csel.value || key(c)===csel.value));
      const ids = new Set(selected.flatMap(p=>p.ids));
      const term = norm(q.value.trim());
      filtered = rows.filter(r=>ids.has(r.plan) && (!d.value || r.domains.includes(d.value)) && (!s.value || s.value===r.status) &&
        norm([r.title_es,r.title_en,r.text,r.category,r.lead,r.code,r.printed_code].join(' ')).includes(term));
      const count = selected.filter(p=>p.g).length;
      const matches = new Set(filtered.map(r=>r.plan)).size;
      const identity=selected.length===1?key(selected[0].c):'all:'+m.value;
      if (lastProfile!==identity) {
        lastProfile=identity;
        showProfile(selected,ids,count);
      }
      find('crpCount').textContent = !ids.size ? t('Sin acciones indexadas para esta selección.','No actions indexed for this selection.') :
        filtered.length + (filtered.length===1?t(' acción en ',' action in '):t(' acciones en ',' actions in ')) + matches + ' CRP';
      find('crpExport').disabled = !filtered.length;
      limit=10;
      list();
    }
    function showProfile(selected,ids,count) {
      find('crpProfile').innerHTML = `<p>${t('Comunidades','Communities')}: ${selected.length} · ${t('Polígonos aproximados','Approximate boundaries')}: ${count} · ${t('Planes indexados','Indexed plans')}: ${ids.size}</p>`;
      if (selected.length===1) {
        const {c,g} = selected[0];
        find('crpProfile').innerHTML += `<h3>${esc(c.comunidad)} · ${esc(c.municipio)}</h3>
          <p>${esc(c.subrecipiente || '')} · ${c.estado==='plan_aprobado'?t('Plan aprobado','Plan approved'):t('Plan en proceso','Plan in progress')}</p>
          <p>${g ? esc(g.fuente) : t('Sin polígono disponible','Boundary unavailable')}</p>
          ${[...ids].map(id=>`<a target="_blank" rel="noopener" href="${esc(plans.get(id).url)}">${esc(plans.get(id).short[lang])} ↗</a>`).join(' ')}`;
        const allRows=rows.filter(r=>ids.has(r.plan));
        const match=doc.by_wcrp_community.find(b=>b.municipio===c.geoid && b.comunidad===c.comunidad);
        find('crpProfile').insertAdjacentHTML('beforeend',`
          <p><a href="?lang=${lang}&amp;community=${encodeURIComponent(key(c))}#crp">${t('Enlace al perfil','Profile permalink')}</a></p>
          ${allRows.length?`<p><b>${t('Plan completo','Full plan')}</b> · ${allRows.length} ${t('acciones','actions')} · ${allRows.filter(r=>r.status==='prioritized').length} ${t('priorizadas','prioritized')} · ${allRows.filter(r=>r.cost_as_stated).length} ${t('con información de costo','with cost information')}</p>
          <p>${t('Financiamiento sin confirmar','Funding unverified')} · ${allRows.filter(r=>r.funding_secured==='not_stated').length} / ${allRows.length}. ${t('No se puede calcular la brecha sin validar costos y fondos.','A funding gap requires verified costs and commitments.')}</p>`:''}
          <div id="crpIndicators"></div>`);
        indicators(find('crpIndicators'),match?.barrios||[]);
      }
    }
    function list() {
      find('crpList').innerHTML = filtered.slice(0,limit).map(r=>{
        const c=owners.get(r.plan);
        return `<details><summary>${esc(r['title_'+lang])}<small>${esc(c.comunidad)} · ${esc(c.municipio)} · ${esc(status(r))} · ${esc(r.status_as_of || plans.get(r.plan).date)}</small></summary>
          <p lang="es">${esc(r.text)}</p>
          ${[[t('Responsable','Lead'),r.lead],[t('Plazo','Timeframe'),r.timeframe],[t('Costo','Cost'),r.cost_as_stated],[t('Financiamiento citado','Funding mentioned'),r.funding_as_stated]].filter(x=>x[1]).map(([k,v])=>`<p><b>${k}</b> · ${esc(String(v))}</p>`).join('')}
          <a target="_blank" rel="noopener" href="${esc(r.source)}">PDF · ${esc(r.printed_code || r.code)} · p. ${r.page} ↗</a> · ${r.reviewed?t('Revisada','Reviewed'):t('Pendiente de cotejo humano','Awaiting human review')}</details>`;
      }).join('');
      find('crpMore').hidden = filtered.length<=limit;
    }
    m.onchange=options;
    csel.onchange=d.onchange=s.onchange=q.oninput=refresh;
    find('crpReset').onclick=()=>{m.value=d.value=s.value=q.value=''; options();};
    find('crpMore').onclick=()=>{limit+=10;list();};
    find('crpInventory').onclick=()=>download('WCRP-inventario',[
      ['geoid','municipio','comunidad','estado_lista_FPR','subrecipiente','poligono_aprox','fuente_limite','error_estimado_m','planes_indexados','acciones_indexadas','id_vivienda','limite_oficial_url','fecha_validacion'],
      ...profiles.map(({c,g,ids})=>[c.geoid,c.municipio,c.comunidad,c.estado,c.subrecipiente,g?'sí':'no',g?.fuente,g?.error_estimado_m,ids.join('|'),rows.filter(r=>ids.includes(r.plan)).length,'','',''])
    ], [...owners.keys()]);
    find('crpExport').onclick=()=>download('WCRP-acciones',[
      ['id','municipio','comunidad','accion_es','action_en','temas','estado_plan','fecha_plan','responsable_plan','plazo_plan','costo_citado','fondos_citados','fuente','pagina','revision_humana','estado_ejecucion','fondos_confirmados_usd','indicador','unidad','linea_base','fecha_base','meta','valor_actual','fecha_medicion','evidencia','entidad_validadora','fecha_validacion'],
      ...filtered.map(r=>[r.id,owners.get(r.plan).municipio,owners.get(r.plan).comunidad,r.title_es,r.title_en,r.domains.join('|'),r.status,plans.get(r.plan).date,r.lead,r.timeframe,r.cost_as_stated,r.funding_as_stated,r.source,r.page,r.reviewed?'sí':'pendiente',...Array(12).fill('')])
    ], unique(filtered.map(r=>r.plan)));
    options();
    const initial=new URLSearchParams(location.search).get('community');
    if (communities.some(c=>key(c)===initial)) {
      csel.value=initial;
      refresh();
    }
  }
})();
