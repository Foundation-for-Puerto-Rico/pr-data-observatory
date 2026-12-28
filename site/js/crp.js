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
    ['vacancy_pct',t('Viviendas desocupadas','Vacant housing units')],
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
        <div class="crp-scroll" tabindex="0"><table><caption>${t('Estimado ± margen de error disponible (puntos porcentuales)','Estimate ± available margin of error (percentage points)')}</caption>
        <thead><tr><th scope="col">${t('Indicador','Indicator')}</th><th scope="col">${first-4}–${first}</th><th scope="col">${last-4}–${last}</th><th scope="col">${t('Cambio','Change')} (pp)</th></tr></thead><tbody></tbody></table></div>
        <p>${t('Fuente: Negociado del Censo de EE. UU., ACS de cinco años. Los períodos se solapan. Las diferencias son descriptivas. No establecen una línea base del plan ni miden el impacto del programa. — indica un dato ausente.','Source: U.S. Census Bureau, five-year ACS. The periods overlap. Differences are descriptive. They do not establish a plan baseline or measure program impact. — indicates missing data.')}</p>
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

  // Map the evidence in each plan. Municipal obligations never enter the action calculator.
  function investment(choose) {
    const pane=find('gapPanel'), points=new Map(W.comm.features.map(f=>[key(f.properties),f.geometry.coordinates]));
    const money=n=>n.toLocaleString('en-US',{style:'currency',currency:'USD',maximumFractionDigits:2,minimumFractionDigits:0});
    // Only simple total amounts/ranges that agree with the source transcription.
    function numbered(r) {
      if (r.cost_kind!=='estimate' || !Number.isFinite(r.cost_usd) || r.cost_usd<=0) return false;
      const parts=(r.cost_as_stated||'').trim().split(/\s*(?:[-–—]|\ba\b)\s*/i);
      const expected=r.cost_usd_high==null?[r.cost_usd]:[r.cost_usd,r.cost_usd_high];
      return parts.length===expected.length && expected.every((n,i)=>n>=expected[0] &&
        /^\$\s*(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?$/.test(parts[i]) &&
        Number(parts[i].replace(/[$,\s]/g,''))===n);
    }
    const project=([x,y])=>[(x+67.36)*419,(18.6-y)*441];
    const path=g=>(g.type==='Polygon'?[g.coordinates]:g.coordinates).flatMap(poly=>poly.map(ring=>
      'M'+ring.map(pt=>project(pt).map(n=>n.toFixed(2)).join(',')).join('L')+'Z')).join('');
    const palette=['#eaf1ed','#c8deda','#93baba','#507c94','#304267'];
    let current=[],scope=[],busy=false,ready=false,fema;
    pane.innerHTML=`
      <summary>${t('Mapa de inversión y brechas de financiamiento','Investment and funding gap map')}</summary>
      <p>${t('Seleccione un punto para examinar un plan. Los puntos indican si hay estimados de costo. Sin evidencia de fondos comprometidos, la brecha real se desconoce.','Select a point to examine a plan. Markers show whether cost estimates are available. The actual gap is unknown without evidence of committed funds.')}</p>
      <div id="gapStats" role="status"></div>
      <div id="gapLoad"></div>
      <div id="gapView" hidden>
        <div class="crp-tools">
          <label><input type="checkbox" id="gapRisk"> ${t('Vulnerabilidad por barrio · 2020–2024','Barrio vulnerability · 2020–2024')}</label>
          <button id="gapBack">${t('Ver todas las comunidades','Show all communities')}</button>
        </div>
        <div id="gapScale" hidden>${t('Menor','Lower')} ${palette.map(x=>`<i style="background:${x}"></i>`).join('')} ${t('Mayor · gris sin datos','Higher · gray unavailable')}</div>
        <div class="gapViewport"><svg viewBox="0 0 950 352" id="gapSvg" role="group" aria-label="${t('Comunidades de Puerto Rico','Puerto Rico communities')}">
          <g id="gapBase"></g><g id="gapBarrios"></g><g id="gapPoints"></g>
        </svg></div>
        <div id="gapLegend"><span>● ${t('Con estimado para simular','Can model an estimate')}</span><span>◆ ${t('Sin estimado apto','No eligible estimate')}</span><span>○ ${t('Sin plan indexado','No indexed plan')}</span></div>
        <p>${t('Solo se admiten montos o rangos simples que coinciden con la transcripción. Se excluyen costos unitarios, textos ambiguos y rangos inconsistentes. Verifique el PDF.','Only simple totals or ranges matching the transcription qualify. Unit costs, ambiguous text and inconsistent ranges are excluded. Check the PDF.')}</p>
        <p id="gapHint">${t('Ubicaciones aproximadas. Use el selector de comunidad para puntos superpuestos.','Approximate locations. Use the community selector for overlapping points.')}</p>
        <div id="gapContext"></div>
      </div>
      <div id="gapCalc"></div>`;
    async function load() {
      if (!pane.open || ready || busy) return;
      busy=true;
      find('gapLoad').textContent=t('Cargando mapa…','Loading map…');
      try {
        const [base,pa]=await Promise.all([fetchJson('data/municipios.geojson'),fetchJson('data/spending_fema_pa.json').catch(()=>null)]);
        fema=pa;
        find('gapBase').innerHTML=base.features.map(f=>`<path d="${path(f.geometry)}"/>`).join('');
        ready=true;
        find('gapLoad').textContent='';
        find('gapView').hidden=false;
        draw();
      } catch {
        find('gapLoad').innerHTML=`<button>${t('Reintentar mapa','Retry map')}</button>`;
        find('gapLoad').querySelector('button').onclick=load;
      } finally {busy=false;}
    }
    pane.ontoggle=load;
    find('gapBack').onclick=()=>choose('');
    find('gapRisk').onchange=async e=>{
      const cb=e.target, layer=find('gapBarrios');
      if(cb.checked && !layer.childElementCount) {
        cb.disabled=true;
        try {
          const areas=await geo();
          layer.innerHTML=areas.features.map(f=>{
            const rank=rankAt('rebuild','overall',W.at.get(f.properties.geoid));
            return `<path fill="${palette[rank-1]||'#bdbdbd'}" d="${path(f.geometry)}"><title>${esc(f.properties.barrio)} · ${rank||'—'}</title></path>`;
          }).join('');
          find('gapLoad').textContent='';
        } catch {
          cb.checked=false;
          find('gapLoad').textContent=t('No se pudo cargar la capa. Vuelva a seleccionarla.','Layer unavailable. Select again to retry.');
        } finally {cb.disabled=false;}
      }
      layer.style.display=cb.checked?'':'none';
      find('gapScale').hidden=!cb.checked;
    };
    function draw() {
      const group=find('gapPoints');
      group.replaceChildren();
      const isFiltered=!!(find('crpD').value || find('crpS').value || find('crpQ').value.trim());
      const single=scope.length===1;
      for (const {c,ids} of scope) {
        const actions=current.filter(r=>ids.includes(r.plan));
        if (!actions.length && (ids.length || isFiltered)) continue;
        const [x,y]=project(points.get(key(c)));
        const estimates=actions.filter(numbered).length;
        const marker=document.createElementNS('http://www.w3.org/2000/svg','g');
        const label=c.comunidad+' · '+c.municipio+' · '+(ids.length?
          actions.length+t(' acciones, ',' actions, ')+estimates+t(' con estimado',' with estimates'):t('Sin plan indexado','No indexed plan'));
        marker.setAttribute('transform',`translate(${x} ${y})`);
        marker.setAttribute('tabindex','0');
        marker.setAttribute('role','button');
        marker.setAttribute('aria-label',label);
        marker.innerHTML=`<title>${esc(label)}</title>${single?'<circle r="14" fill="none" stroke="#172d49" stroke-width="2"/>':''}`+
          (estimates?'<circle r="7" fill="#007567" stroke="white"/>':ids.length?'<path d="M0 -8L8 0L0 8L-8 0Z" fill="#aa4800" stroke="white"/>':'<circle r="5" fill="white" stroke="#546373" stroke-width="2"/>');
        marker.onmouseenter=marker.onfocus=()=>{find('gapHint').textContent=label;};
        marker.onclick=()=>choose(key(c));
        marker.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();marker.onclick();}};
        group.appendChild(marker);
      }
      const c=scope[0]?.c;
      find('gapHint').textContent=single?c.comunidad+' · '+c.municipio:t('Puntos aproximados. Use el selector de comunidad si se superponen.','Approximate points. Use the community selector for overlapping markers.');
      const index=c&&fema?fema.geo.ids.indexOf(c.geoid):-1;
      const values=fema?.by_muni.usd[index];
      find('gapContext').textContent=single && values && values.every(Number.isFinite)?
        'OpenFEMA · '+c.municipio+' · '+fema.read+' · '+money(values.reduce((a,b)=>a+b,0))+
        t(' en obligaciones federales de Asistencia Pública en el municipio. No se asignan a estas acciones.',' in municipal Public Assistance federal obligations. These amounts are not attributed to CRP actions.'):'';
    }
    function scenario(eligible) {
      const calc=find('gapCalc');
      calc.replaceChildren();
      if (!eligible.length) {
        if(scope.length===1 && current.length) calc.textContent=t('No hay estimados aptos para simular en esta selección. Consulte las páginas de los planes abajo.','No eligible estimates for this selection. See the cited plan pages below.');
        return;
      }
      calc.innerHTML=`<h4>${t('Simular una brecha por acción','Model an action funding gap')}</h4>
        <label>${t('Acción con estimado','Action with estimate')}<select id="gapAction">${eligible.map((r,i)=>`<option value="${i}">${esc(r['title_'+lang])}</option>`).join('')}</select></label>
        <p id="gapCost"></p>
        <label>${t('Fondos hipotéticos (USD)','Hypothetical funding (USD)')}<input id="gapFunds" type="number" min="0" step="0.01"></label>
        <output id="gapResult" aria-live="polite"></output>
        <p>${t('Simulación local. Se resta el monto indicado de cada extremo del estimado, con mínimo de cero. Se excluyen costos unitarios. Los filtros reinician la simulación.','Local scenario. Subtract the entered funds from each end of the estimate, floored at zero. Unit costs are excluded. Filters reset the scenario.')}</p>`;
      const funds=find('gapFunds'), action=find('gapAction');
      function update() {
        const r=eligible[Number(action.value)];
        const n=funds.valueAsNumber;
        const difference=v=>Math.max(0,Math.round(v*100)-Math.round(n*100))/100;
        const lo=difference(r.cost_usd),hi=difference(r.cost_usd_high??r.cost_usd);
        find('gapResult').textContent=!funds.validity.valid?t('Revise el monto.','Check amount.'):!Number.isFinite(n)?
          t('Brecha desconocida. Ingrese un monto para simular.','Gap unknown. Enter an amount to model it.'):
          t('Brecha simulada · ','Modeled gap · ')+money(lo)+(hi===lo?'':' – '+money(hi));
      }
      action.onchange=()=>{
        const r=eligible[Number(action.value)];
        find('gapCost').innerHTML=`${esc(r.cost_as_stated)} · <a href="${esc(r.source)}" target="_blank" rel="noopener">PDF · p. ${r.page} ↗</a>`;
        funds.value='';
        update();
      };
      funds.oninput=update;
      action.onchange();
    }
    if(new URLSearchParams(location.search).get('investment')==='1') pane.open=true;
    return (selection,actions)=>{
      scope=selection;
      current=actions;
      const eligible=current.filter(numbered);
      find('gapStats').innerHTML=[
        [current.length,t('Acciones','Actions')],
        [current.filter(r=>r.status==='prioritized').length,t('Priorizadas','Prioritized')],
        [eligible.length,t('Aptas para simular','Eligible for modeling')],
        [current.filter(r=>r.funding_secured==='not_stated').length,t('Fondos sin verificar','Funding unverified')]
      ].map(([n,label])=>`<div><b>${n}</b>${label}</div>`).join('');
      if(ready) draw();
      scenario(scope.length===1?eligible:[]);
    };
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
      <button id="crpReset">${t('Borrar filtros','Clear filters')}</button></div>
      <details id="gapPanel"></details>
      <div id="crpProfile"></div>
      <div class="crp-tools"><strong id="crpCount" role="status"></strong>
      <button id="crpExport">${t('Seguimiento filtrado','Filtered tracker')} CSV</button>
      <button id="crpInventory">${t('Inventario completo','Full inventory')} CSV</button></div>
      <p>${t('El inventario incluye todas las comunidades geográficas. Los campos de seguimiento se dejan en blanco para validación. No sume costos de distintos planes.','The inventory includes all geographic communities. Tracking fields are blank for validation. Do not add costs across plans.')}</p>
      <div id="crpList"></div><button id="crpMore">${t('Ver más','Show more')}</button>`;
    const m=find('crpM'), csel=find('crpC'), d=find('crpD'), s=find('crpS'), q=find('crpQ');
    let filtered, limit;
    const updateGap=investment(id=>{
      if (!id) { m.value=''; options(); }
      else { csel.value=id; refresh(); }
    });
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
      updateGap(selected,filtered);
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
          <p><a href="?lang=${lang}&amp;community=${encodeURIComponent(key(c))}#crp">${t('Enlace al perfil','Profile permalink')}</a> · <a href="?lang=${lang}&amp;investment=1&amp;community=${encodeURIComponent(key(c))}#crp">${t('Mapa de inversión','Investment map')}</a></p>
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
