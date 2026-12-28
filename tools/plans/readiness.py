"""Evidence coverage for indexed CRP actions. Never score a community's need."""
import re


def review(text):
    s=text.strip()
    if any(x in s for x in ('*','+','%','/','$3.000','8,000,00-')) or s.endswith((',', ' del',' de',' que')):
        return 'Cotejar nota, límite o transcripción',None,None
    if re.search(r'unidades|inspecciones|voluntario|MTB|mínimo|mantenimiento|anual|mensual',s,re.I):
        return 'Verificar alcance o componentes',None,None
    if s in ('$1.5 millones - $10 millones','Centro comunal: $1.5 M','$1 millón'):
        return 'Escala en millones',*{'$1.5 millones - $10 millones':(1500000,10000000),
            'Centro comunal: $1.5 M':(1500000,1500000),'$1 millón':(1000000,1000000)}[s]
    amount=r'\$\s*((?:\d{1,3}(?:,\d{3})+|\d+)(?:\.\d{1,2})?)'
    m=re.fullmatch(r'(?:Entre )?'+amount+r'(?:\s*(?:[-–—]|a)\s*'+amount+r')?(?:\s+(?:para |aprox|\(|en gastos)[^$]*)?',s,re.I)
    if m:
        low,high=[float(x.replace(',','')) if x else None for x in m.groups()]
        if low>0 and (high is None or high>=low):
            return 'Estimado condicionado',low,high or low
    return 'Validar importes en PDF',None,None


def annotate(rows,doc,rvi):
    actions={a['id']:a for a in doc['items']}
    levels=rvi['series']['levels']['overall'][-1]
    assert len(levels)==len(rvi['geo']['ids'])
    ranks=dict(zip(rvi['geo']['ids'],levels))
    for row in rows:
        a=actions[row['id']]
        ids=next((x['barrios'] for x in doc['by_wcrp_community']
                  if x['comunidad']==row['comunidad'] and a['plan'] in x['plans']),[])
        context=' | '.join(f'{i} · {ranks[i]}/5' for i in ids if ranks.get(i) in set('12345'))
        lead=a['lead'] or ''
        term=a['timeframe'] or ''
        score=sum(map(bool,[lead,term,row['minimo']]))
        row.update(responsable=lead,plazo=term,documentacion=score,
                   vulnerabilidad=context or 'Sin referencia',
                   periodo=rvi['series']['windows'][-1])
        if row['tipo']=='Revisar texto':
            reason,lo,hi=review(row['costo'])
            row.update(revision=reason,candidato_min=lo,candidato_max=hi)
        else:
            row.update(revision='',candidato_min=None,candidato_max=None)
        row['pendientes']=' · '.join(k for k,v in [('Responsable',lead),('Plazo',term),
            ('Costo comparable',row['minimo'])] if not v) or 'Validar alcance y financiamiento'

