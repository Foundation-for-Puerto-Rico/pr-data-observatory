// Join only actions from the community's own plan. Load on demand.
(() => {
  const box = document.getElementById('crp'), body = document.getElementById('crpBody');
  const lang = I18N.lang === 'es' ? 'es' : 'en';
  const t = (es, en) => lang === 'es' ? es : en;
  const find = id => body.querySelector('#' + id);
  const norm = s => s.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase();
  const key = c => c.geoid + ':' + c.comunidad;
  // Scanned originals on PRDOH's WCRP page. No inferred actions enter the catalog.
  const scans = new Map([
  [
    "72113:Bélgica",
    "https://recuperacion.pr.gov/wcrp/api/blob/assets/planes/2025-12-11-PLN_WCRP_CRP_Final%20Plan_Belgica_v1.pdf"
  ],
  [
    "72113:Centro Urbano de Ponce",
    "https://recuperacion.pr.gov/wcrp/api/blob/assets/planes/2025-12-11-PLN_WCRP_CRP_Final%20Plan_Ponce_v1.pdf"
  ],
  [
    "72125:Centro Urbano de San Germán",
    "https://recuperacion.pr.gov/wcrp/api/blob/assets/planes/2025-12-11-PLN_WCRP_CRP_Final%20Plan_SanGerman_v1.pdf"
  ]
]);
  const scannedPlan = c=>scans.get(key(c)) || "";
  // Page guide to the three scanned PDFs only. Labels are editorial summaries.
  // Keep these out of plan_items, action counts, cost scenarios and exports.
  const scanPages = {
    Belgica: [
      [43,"1.1.1","Comité de implementación y monitoreo","Implementation and monitoring committee"],
      [44,"1.2.1","Censo de necesidades y voluntariado","Needs and volunteer census"],
      [45,"2.1.1","Asesoría para reforzar viviendas","Home reinforcement advice"],
      [46,"2.2.1","Orientación sobre titularidad y tenencia","Property title and tenure guidance"],
      [47,"3.1.1","Mantenimiento preventivo ante inundaciones","Preventive maintenance for flooding"],
      [48,"3.1.2","Rutas de desalojo y protocolos de inundación","Evacuation routes and flood protocols"],
      [49,"4.1.1","Información antes de eventos atmosféricos","Weather preparedness outreach"],
      [50,"4.1.2","Brigadas para atender a adultos mayores","Volunteer teams supporting older residents"],
      [51,"5.1.1","Incentivos comerciales en la Gran Vía","Business incentives on Gran Vía"],
      [59,"","Asistencia técnica para mejoras estructurales","Technical help for structural improvements"],
      [59,"","Recursos para mejoras de vivienda","Resources for home repairs"],
      [60,"","Infraestructura verde contra inundaciones","Green infrastructure for flood mitigation"],
      [60,"","Huertos en solares en desuso","Gardens on unused lots"],
      [61,"","Talleres y simulacros de emergencia","Emergency training and drills"],
      [61,"","Inversión y rehabilitación de infraestructura","Infrastructure investment and rehabilitation"],
      [62,"","Actividades culturales y patrimonio","Cultural events and heritage"],
      [62,"","Control de tráfico y calles completas","Traffic management and complete streets"]
    ],
    Ponce: [
      [45,"1.1.1","Comités del Centro Urbano y Betances","Downtown and Betances committees"],
      [46,"1.1.2","Apoyo emocional en Betances","Emotional support in Betances"],
      [47,"2.1.1","Orientación sobre derechos de propiedad","Property rights guidance"],
      [48,"3.1.1","Prevención de inundaciones en Betances","Flood prevention in Betances"],
      [49,"4.1.1","Recursos para proteger viviendas","Resources for home protection"],
      [50,"5.1.1","Talleres de restauración resiliente","Resilient restoration workshops"],
      [51,"5.2.1","Mercados artesanales y gastronómicos","Craft and food markets"],
      [52,"5.2.2","Comité de revitalización histórica","Historic revitalization committee"],
      [53,"6.1.1","Arte comunitario para reducir la velocidad vehicular","Community art for traffic calming"],
      [54,"6.2.1","Espacios para huertos comunitarios","Sites for community gardens"],
      [55,"6.3.1","Luminarias artísticas","Artistic lighting"],
      [56,"6.4.1","Desarrollo comercial en Betances y PR-14","Business development in Betances and along PR-14"],
      [64,"","Humedales y áreas inundables","Wetlands and flood storage"],
      [64,"","Capacitación en protección temporal","Temporary protection training"],
      [65,"","Acompañamiento en emergencias","Emergency buddy system"],
      [65,"","Siembra de árboles y arbustos nativos","Native trees and shrubs"],
      [66,"","Talleres de cultivo urbano","Urban gardening workshops"],
      [66,"","Sombra en espacios urbanos","Shade in urban spaces"],
      [67,"","Acceso a cursos subvencionados","Access to subsidized training"]
    ],
    SanGerman: [
      [49,"1.1.1","Alianzas para fortalecer la organización comunitaria","Community organizing partnerships"],
      [50,"1.2.1","Comité de revitalización histórica y resiliencia","Heritage and resilience committee"],
      [51,"2.1.1","Emprendimiento y espacio de trabajo compartido","Entrepreneurship and coworking space"],
      [52,"2.2.1","Señalización de calles y lugares turísticos","Street and tourist signage"],
      [53,"3.1.1","Mejoras al alumbrado","Lighting improvements"],
      [54,"3.2.1","Continuidad del servicio de agua y electricidad","Water and electricity continuity"],
      [55,"3.3.1","Censo de necesidades y recursos para emergencias","Emergency needs and resources census"],
      [56,"3.3.2","Edificio para servicios durante emergencias","Resilient building for emergency services"],
      [67,"","Reutilización de edificios históricos","Historic building reuse"],
      [67,"","Protección de estructuras históricas","Historic building protection"],
      [68,"","Delimitación de estacionamientos","Parking designation"],
      [68,"","Medidas ante el ruido excesivo","Excessive noise mitigation"],
      [69,"","Incentivos para tecnologías comerciales","Technology incentives for businesses"],
      [69,"","Energía alterna para comerciantes","Alternative energy for businesses"],
      [70,"","Recogido de basura","Waste collection"],
      [70,"","Orientación sobre disposición de residuos","Waste disposal guidance"],
      [71,"","Inspección del sistema de drenaje","Drainage system inspections"],
      [71,"","Protocolo de contingencia del casco urbano","Downtown contingency protocol"],
      [72,"","Mobiliario de plaza para emergencias","Emergency support in the town square"],
      [72,"","Eventos culturales sostenibles","Sustainable cultural events"]
    ]
  };
  function readingGuide(c) {
    const pages=scanPages[scannedPlan(c).split('_').at(-2)];
    const label=t('Guía de lectura del PDF','PDF reading guide');
    find('crpProfile').insertAdjacentHTML('beforeend',`<h4>${label} · ${pages.length}</h4>
      <p><a target="_blank" rel="noopener" href="${scannedPlan(c)}">${t('Plan escaneado de Vivienda','Scanned PRDOH plan')} (PDF) ↗</a></p>
      <p>${t('Resúmenes de FPR basados en reconocimiento de texto, pendientes de revisión humana. Consulte cada página. Estas entradas se excluyen de los filtros generales, los conteos de acciones y las simulaciones.','FPR summaries based on text recognition, awaiting human review. Check each page. These entries are excluded from general filters, action totals and simulations.')}</p>
      <label>${t('Buscar en esta guía','Search this guide')}<input id="scanQuery" type="search"></label>
      <ol id="scanResults"></ol>`);
    const input=find('scanQuery');
    input.oninput=()=>{
      const term=norm(input.value.trim());
      find('scanResults').innerHTML=pages.filter(row=>norm(row.join(' ')).includes(term)).map(([p,code,es,en])=>
        `<li><a target="_blank" rel="noopener" href="${scannedPlan(c)}#page=${p}">${code||t('Apéndice 1','Appendix 1')} · ${esc(t(es,en))} · p. ${p} ↗</a></li>`
      ).join('')||`<li>${t('Sin coincidencias','No matches')}</li>`;
    };
    input.oninput();
  }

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
    ['internet_subscription_pct',t('Hogares con suscripción a internet','Households with an internet subscription')],
    ['acs_under18_pct',t('Menores de 18 años','Under age 18')],
    ['acs_age18to44_pct',t('Personas de 18 a 44 años','Ages 18–44')],
    ['acs_age45to64_pct',t('Personas de 45 a 64 años','Ages 45–64')],
    ['acs_female_pct',t('Mujeres y niñas','Women and girls')],
    ['acs_family_households_pct',t('Hogares familiares','Family households')],
    ['acs_living_alone_pct',t('Hogares de una persona','One-person households')],
    ['acs_veteran_pct',t('Veteranos entre civiles de 18 años o más','Veterans among civilians aged 18+')],
    ['acs_pan_hh_pct',t('Hogares que recibieron PAN','Households receiving nutrition assistance')],
    ['acs_no_hs_pct',t('Personas de 25 años o más sin diploma de escuela superior','Adults 25+ without a high school diploma')],
    ['bachelors_pct',t('Personas de 25 años o más con bachillerato o grado superior','Adults 25+ with a bachelor’s degree or higher')],
    ['employment_rate_pct',t('Personas de 16 años o más con empleo','Employed share of people aged 16+')],
    ['owner_occupied_pct',t('Viviendas ocupadas por sus dueños entre las ocupadas','Owner-occupied share of occupied homes')],
    ['overcrowded_pct',t('Viviendas con más de una persona por cuarto','Homes with over one person per room')],
    ['seasonal_pct',t('Viviendas de uso estacional u ocasional','Seasonal or occasional-use units')],
    ['other_vacant_pct',t('Viviendas en la categoría de otras desocupadas','Units classified as other vacant')],
    ['detached_house_pct',t('Casas unifamiliares independientes','Single-family detached houses')],
    ['apartments_5plus_pct',t('Viviendas en edificios de cinco unidades o más','Units in buildings of five or more')],
    ['mobile_home_pct',t('Casas móviles','Mobile homes')],
    ['no_internet_pct',t('Hogares sin acceso a internet','Households without internet access')],
    ['acs_english_lt_very_well_pct',t('Personas de 5 años o más que hablan inglés menos que muy bien','People aged 5+ speaking English less than very well')]
  ];
  let census, comparisons;
  function benchmarks() {
    return comparisons ||= Promise.all(['population','housing','economy'].map(async file=>{
      const data=await fetchJson('data/'+file+'_series.json');
      return data.vars.filter(v=>v.years).map(v=>[v.key,{series:v,ids:data.geo.ids}]);
    })).then(groups=>new Map(groups.flat())).catch(()=>{ comparisons=null; return new Map(); });
  }
  async function indicators(panel, codes, community) {
    panel.textContent=t('Cargando indicadores…','Loading indicators…');
    try {
      const [acs,areas,peers] = await Promise.all([census ||= fetchJson('data/acs_barrio.json'),codes.length?geo():{features:[]},benchmarks()]);
      if (!panel.isConnected) return;
      const names = new Map(areas.features.map(({properties:p})=>[p.geoid,p.barrio+' · '+p.municipality]));
      const years = acs.windows.slice().sort((a,b)=>a-b);
      const first=years[0], last=years[years.length-1];
      const fmt = n=>n.toLocaleString(lang==='es'?'es-PR':'en-US',{minimumFractionDigits:1,maximumFractionDigits:2});
      const weak = (v,m)=>Number.isFinite(v) && (v===100 ? !(m>0) : m>0 && m>Math.abs(v)/2);   // the rule of chat.js (chUnreliable, chWhole)
      const tag = s=>`<small>${s}</small>`;
      const cell = (v,m)=>Number.isFinite(v)?fmt(v)+'%'+(Number.isFinite(m)?' ± '+fmt(m):'')+(weak(v,m)?tag(t('poco confiable','unreliable')):''):'—';
      const shared = Math.max(0,5-(last-first))/5;   // years the two periods share: the Census Bureau's test for overlapping estimates
      const uncertainty = (d,a,b)=>{
        if (!(Number.isFinite(a) && Number.isFinite(b) && a>=0 && b>=0)) return tag(t('sin margen comparable','no comparable margin'));
        return Math.abs(d)<=Math.sqrt((1-shared)*(a*a+b*b))?tag(t('sin cambio claro','no clear change')):'';
      };
      panel.innerHTML=`<h4>${t('Indicadores y comparaciones','Indicators and comparisons')}</h4>
        <label ${codes.length?'':'hidden'}>${t('Barrio de referencia','Reference barrio')}<select>${codes.map(id=>`<option value="${esc(id)}">${esc(names.get(id)||id)}</option>`).join('')}</select></label>
        <p>${!codes.length?t('Sin barrio vinculado. Se muestran el municipio y Puerto Rico.','No linked barrio. Showing municipal and Puerto Rico estimates.'):t('Los valores cubren el barrio completo. Se muestra por separado cada barrio que abarca más del 1% del polígono comunitario aproximado.','Values cover the entire barrio. Each barrio covering more than 1% of the approximate community outline is shown separately.')}</p>
        ${peers.size?'':`<p>${t('No se pudieron cargar las comparaciones.','Comparison data unavailable.')} <button id="crpRetry">${t('Reintentar','Retry')}</button></p>`}
        <label>${t('Buscar indicador','Find indicator')}<input id="crpMeasure" type="search"></label>
        <div class="crp-scroll" tabindex="0"><table><caption>${t('Estimado ± margen de error disponible (puntos porcentuales)','Estimate ± available margin of error (percentage points)')}</caption>
        <thead><tr><th scope="col">${t('Indicador','Indicator')}</th>${codes.length?`<th scope="col">Barrio<br>${first-4}–${first}</th><th scope="col">Barrio<br>${last-4}–${last}</th>`:''}<th scope="col">${esc(community.municipio)}<br>${last-4}–${last}</th><th scope="col">Puerto Rico<br>${last-4}–${last}</th>${codes.length?`<th scope="col">${t('Cambio del barrio','Barrio change')} (pp)</th>`:''}</tr></thead><tbody></tbody></table></div>
        <p>${t('Fuente: Negociado del Censo de EE. UU., ACS de cinco años. Los períodos se solapan. Las diferencias son descriptivas. No establecen una línea base del plan ni miden el impacto del programa. — indica un dato ausente.','Source: U.S. Census Bureau, five-year ACS. The periods overlap. Differences are descriptive. They do not establish a plan baseline or measure program impact. — indicates missing data.')}</p>
        <p>${t('Poco confiable: el margen de error es mayor que la mitad del estimado, o el estimado es exactamente 100% sin margen. Sin cambio claro: la diferencia no supera el margen de error, al 90% de confianza.','Unreliable: the margin of error is larger than half the estimate, or the estimate is exactly 100% with no margin. No clear change: the difference is within the margin of error, at 90% confidence.')}</p>`;
      const selector=panel.querySelector('select');
      function draw() {
        const i=acs.geo.ids.indexOf(selector.value);
        const query=norm(find('crpMeasure').value.trim());
        panel.querySelector('tbody').innerHTML=measures.filter(([,label])=>norm(label).includes(query)).map(([k,label])=>{
          const peer=peers.get(k);
          const compare=id=>{
            const j=peer?.ids.indexOf(id);
            return cell(peer?.series.years[last]?.[j],peer?.series.moe?.[last]?.[j]);
          };
          const columns=`<td>${compare(community.geoid)}</td><td>${compare('72')}</td>`;
          if (!codes.length) return `<tr><th scope="row">${label}</th>${columns}</tr>`;
          const series=acs.vars.find(v=>v.key===k);
          const a=series?.years[first]?.[i], b=series?.years[last]?.[i];
          const delta=Number.isFinite(a)&&Number.isFinite(b)?Math.round((b-a)*100)/100:null;
          const ma=series?.moe?.[first]?.[i], mb=series?.moe?.[last]?.[i];
          return `<tr><th scope="row">${label}</th><td>${cell(a,ma)}</td><td>${cell(b,mb)}</td>${columns}<td>${delta===null?'—':(delta>0?'+':'')+fmt(delta||0)+uncertainty(delta,ma,mb)}</td></tr>`;
        }).join('') || `<tr><td colspan="${codes.length?6:3}">${t('Sin indicadores coincidentes','No matching indicators')}</td></tr>`;
      }
      find('crpMeasure').oninput=draw;
      if (!peers.size) find('crpRetry').onclick=()=>indicators(panel,codes,community);
      selector.onchange=draw;
      draw();
    } catch {
      census=null;
      panel.innerHTML=`<button type="button">${t('Reintentar carga de indicadores','Retry loading indicators')}</button>`;
      panel.querySelector('button').onclick=()=>indicators(panel,codes,community);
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
      <details><summary>${t('Costos y avance de las acciones','Action costs and progress')}</summary>
      <p id="gapBreakdown" aria-live="polite"></p>
      <p>${t('Los montos simples pueden incluir gastos operacionales. Verifique el alcance y la duración antes de presupuestar. La prioridad del plan no acredita ejecución ni fondos comprometidos.','Simple amounts may include operating costs. Check scope and duration before budgeting. Plan priority does not establish implementation or committed funding.')}</p></details>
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
      const labels=[t('Rango','Range'),t('Monto único','Single amount'),t('Recurrente o mixto','Recurring or mixed'),
        t('Por unidad o mixto','Per unit or mixed'),t('Revisar texto','Review text'),t('Sin dato','No data')];
      const counts=labels.map(()=>0);
      for(const r of current){
        const raw=(r.cost_as_stated||'').trim();
        const bucket=!raw?5:numbered(r)?(r.cost_usd_high==null?1:0):
          /\b(anual(?:es|mente)?|mensual(?:es|mente)?|recurrente|al mes|al año|por año|por mes|semanal)\b/i.test(raw)?2:
          r.cost_kind==='unit_cost'||/\b(por|cada|unidad)\b/i.test(raw)?3:4;
        counts[bucket]++;
      }
      find('gapBreakdown').textContent=labels.map((label,i)=>label+' ('+counts[i]+')').join(' · ');
      const documented=eligible.filter(r=>r.lead && r.timeframe);
      find('gapBreakdown').textContent+=' · '+t('Responsable, plazo y costo simple en el índice','Lead, timeframe and simple cost in the index')+
        ' ('+documented.length+'/'+current.length+'). '+t('Un dato ausente puede estar en el PDF.','Missing fields may appear in the PDF.');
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
        if(!ids.size && scannedPlan(c)) {
          readingGuide(c);
        }
        const match=doc.by_wcrp_community.find(b=>b.municipio===c.geoid && b.comunidad===c.comunidad);
        find('crpProfile').insertAdjacentHTML('beforeend',`
          <p><a href="?lang=${lang}&amp;community=${encodeURIComponent(key(c))}#crp">${t('Enlace al perfil','Profile permalink')}</a> · <a href="?lang=${lang}&amp;investment=1&amp;community=${encodeURIComponent(key(c))}#crp">${t('Mapa de inversión','Investment map')}</a></p>
          ${allRows.length?`<p><b>${t('Plan completo','Full plan')}</b> · ${allRows.length} ${t('acciones','actions')} · ${allRows.filter(r=>r.status==='prioritized').length} ${t('priorizadas','prioritized')} · ${allRows.filter(r=>r.cost_as_stated).length} ${t('con información de costo','with cost information')}</p>
          <p>${t('Financiamiento sin confirmar','Funding unverified')} · ${allRows.filter(r=>r.funding_secured==='not_stated').length} / ${allRows.length}. ${t('No se puede calcular la brecha sin validar costos y fondos.','A funding gap requires verified costs and commitments.')}</p>`:''}
          <div id="crpIndicators"></div>`);
        indicators(find('crpIndicators'),match?.barrios||[],c);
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
