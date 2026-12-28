"""Generate an internal, read-only CRP investment review from verified public plans."""
import csv
import json
import re
import sys
from collections import Counter
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from tools.plans import investment_pilot as pa

ROOT = pa.ROOT
CACHE = ROOT/'cache'
OUT = CACHE/'portfolio'
HMA = 'https://www.fema.gov/api/open/v2/HmaSubapplications'
N = pa.normalize


def cost(r):
    raw = (r['cost_as_stated'] or '').strip()
    if not raw:
        return 'Sin dato', None, None
    periodic = re.search(r'\b(anual(?:es|mente)?|mensual(?:es|mente)?|recurrente|al mes|al ano|por ano|por mes|semanal)\b', N(raw))
    if periodic:
        return 'Recurrente o mixto', None, None
    if r['cost_kind'] == 'unit_cost' or re.search(r'\b(por|cada|unidad)\b', N(raw)):
        return 'Por unidad o mixto', None, None
    parts = re.split(r'\s*(?:[-–—]|\ba\b)\s*', raw, flags=re.I)
    nums = [r['cost_usd']]
    if r['cost_usd_high'] is not None:
        nums.append(r['cost_usd_high'])
    if (r['cost_kind']=='estimate' and len(parts)==len(nums) and nums[0] and nums[-1]>=nums[0]>0
        and all(re.fullmatch(r'\$\s*(?:\d+|\d{1,3}(?:,\d{3})+)(?:\.\d{1,2})?', s)
                and float(re.sub(r'[$,\s]', '', s))==v for s,v in zip(parts, nums))):
        return ('Rango' if len(nums)==2 else 'Monto único'), nums[0], nums[-1]
    return 'Revisar texto', None, None


TOPICS = {'Culvert':r'alcantarill|drenaje|pluvial','Landslide stabilization':r'deslizamiento|estabiliza.+talud',
          'Shoreline and/or bank stabilization':r'erosion costera|erosion de la costa',
          'Wastewater and/or sanitary sewer system':r'aguas usadas|alcantarillado sanitario',
          'Detention/retention basins':r'charca de retencion|laguna de retencion',
          'Floodplain and stream restoration':r'restauracion.+(?:rio|quebrada)'}


def read(p):
    return json.loads(p.read_bytes())


def table(name, rows):
    with (OUT/name).open('w',encoding='utf-8-sig',newline='') as f:
        w=csv.writer(f)
        w.writerow(rows[0])
        for row in rows:
            w.writerow(["'"+v if isinstance(v,str) and re.match(r'^\s*[=+@-]',v) else v for v in row.values()])


def refresh():
    import requests
    CACHE.mkdir(exist_ok=True)
    h=requests.get(HMA,params={'$filter':"subapplicantStateAbbreviation eq 'PR'",'$top':10000},timeout=90)
    h.raise_for_status()
    hud=read(ROOT/'site/data/spending_cdbgdr.json')
    awards=[]
    for page in range(1,101):
        body=dict(subawards=True,filters=dict(award_type_codes=['02','03','04','05'],award_ids=hud['awards'],
                  time_period=[dict(start_date='2017-10-01',end_date='2026-09-30')]),
                  fields=['Sub-Award ID','Sub-Award Description','Prime Award ID','Sub-Award Amount','Sub-Awardee Name'],
                  limit=100,page=page,sort='Sub-Award Amount',order='desc')
        res=requests.post('https://api.usaspending.gov/api/v2/search/spending_by_award/',json=body,timeout=90)
        res.raise_for_status()
        data=res.json()
        awards.extend(data['results'])
        if not data['page_metadata']['hasNext']:
            break
    else:
        raise ValueError('Incomplete HUD results')
    (CACHE/'pr-fema.json').write_text(json.dumps(pa.fetch()),encoding='utf8')
    (CACHE/'mitigation.json').write_bytes(h.content)
    (CACHE/'sub.json').write_text(json.dumps(awards),encoding='utf8')


def reconcile(projects, evidence):
    """Attach COR3 review notes only by exact disaster, worksheet and FEMA ID."""
    index = {}
    for item in evidence:
        key = tuple(str(item[k]).strip() for k in ('desastre','pw','id_fema'))
        if not item['id_cor3'].strip():
            continue
        if key in index or not item['evidencia'].startswith('https://'):
            raise ValueError('Duplicate COR3 reference or missing source')
        index[key]=item
    for item in projects:
        key=tuple(str(item[k]).strip() for k in ('desastre','pw','id_fema'))
        if key in index:
            record=index.pop(key)
            for k in ('id_cor3','ubicacion','alcance','evidencia','avance','fecha'):
                item[k]=record[k]
            item['estado']='Referencia COR3 por validar'
    if index:
        raise ValueError('Unmatched COR3 identifier')
    return projects


def build():
    doc, entries = pa.gate.audit(pa.gate.live())
    if '--refresh' in sys.argv:
        refresh()
    plans = {p['id']:p for p in entries.values() if p['mode']=='indexed'}
    source = read(CACHE/'pr-fema.json')
    _,leads = pa.screen(doc, entries, source['rows'])
    hud = read(ROOT/'site/data/spending_cdbgdr.json')
    hma = read(CACHE/'mitigation.json')
    apps = hma['HmaSubapplications']
    if not 0<len(apps)<10000 or any(x['subapplicantStateAbbreviation']!='PR' for x in apps):
        raise ValueError('Check HMA pagination and state')
    rows = []
    for a in doc['items']:
        if a['plan'] not in plans:
            continue
        p = plans[a['plan']]
        i = hud['geo']['ids'].index(p['municipio'])
        town = hud['geo']['names'][i]
        kind, low, high = cost(a)
        title = N(a['title_es'])
        capital = bool(re.match(r'(construir|reconstruir|instalar|rehabilitar|ampliar|construccion|rehabilitacion|reconstruccion|instalacion)\b', title))
        mitigation = sorted({x['subapplicationIdentifier'] for x in apps
            if x['status'] in ('Approved','Subaward Accepted') and x['primarySubactivity'] in TOPICS
            and N(x['benefitingCounties']).removesuffix(' municipio')==N(town)
            and re.search(TOPICS[x['primarySubactivity']],N(a['text']))})
        refs = [x for x in leads if x['accion']==a['id']]
        rows.append(dict(comunidad=p['community'],municipio=town,id=a['id'],accion=a['title_es'],
            plan='Priorizada' if a['status']=='prioritized' else 'Propuesta',
            costo=a['cost_as_stated'] or '',tipo=kind,minimo=low,maximo=high,
            capital='Posible obra' if capital else 'Sin clasificar',
            pa=' | '.join(f"DR {x['desastre']} PW {x['pw']} · {x['proyecto']}" for x in refs),
            hma=' | '.join(mitigation),hud=' | '.join(str(y) for y,v in zip(hud['years'],hud['by_muni']) if v[i]>0),
            compromiso='Sin verificar',ejecucion='Sin verificar',brecha='Sin determinar',
            fuente=a['source'],pagina=a['page']))
    OUT.mkdir(exist_ok=True)
    from tools.plans.readiness import annotate
    annotate(rows,doc,read(ROOT/'site/data/wcrp_rvi_barrio.json'))
    table('Acciones.csv',rows)
    flagged=[r for r in rows if r['revision']]
    if flagged:
        table('Revision-costos.csv',flagged)
    ids={i for row in rows for i in row['hma'].split(' | ') if i}
    if ids:
        table('Mitigacion.csv',[{k:x[k] for k in ('subapplicationIdentifier','benefitingCounties',
              'primarySubactivity','status','fiscalYear','subapplicantName','id')}
              for x in apps if x['subapplicationIdentifier'] in ids])
    awards=read(CACHE/'sub.json')
    planning=[x for x in awards if x['Prime Award ID'] in hud['awards']
              and 'WCRP' in (x['Sub-Award Description'] or '').upper()]
    if planning:
        table('WCRP-programa.csv',[{k:x[k] for k in ('Prime Award ID','Sub-Award ID',
              'Sub-Award Description','Sub-Awardee Name')} for x in planning])
    projects={(x['desastre'],x['pw']):x for x in leads}
    if projects:
        checks=[dict(desastre=d,pw=p,id_fema=x['id_fema'],obra=x['proyecto'],
            fuente=x['fuente_fema'],id_cor3='',ubicacion='',alcance='',evidencia='',avance='',fecha='',
            estado='Pendiente de cotejo') for (d,p),x in projects.items()]
        path=CACHE/'cor3-review.csv'
        if path.exists():
            with path.open(encoding='utf-8-sig',newline='') as f:
                reconcile(checks,csv.DictReader(f))
        table('Cotejo-COR3.csv',checks)
    page=Path(__file__).with_suffix('.html').read_text(encoding='utf8')
    data=json.dumps(rows,ensure_ascii=False).replace('<',r'\u003c')
    (OUT/'Inversion.html').write_text(page.replace('__ROWS__',data).replace('__DATE__',source['read'][:10]).replace('__HMA__',hma['metadata']['rundate'][:10]),encoding='utf8')
    print(Counter(x['tipo'] for x in rows),len(rows),sum(bool(x['hma']) for x in rows),sum(bool(x['hud']) for x in rows),sum(x['capital']=='Posible obra' for x in rows))


if __name__=='__main__':
    build()
