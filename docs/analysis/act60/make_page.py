"""Run python docs/analysis/act60/make_page.py from the repository root."""
from pathlib import Path
import json
from html import escape

site = Path('site')
data = json.loads((site / 'data/act60.json').read_text('utf8'))
rows = data['rows']
sources = {
    'FPR 2023': 'https://foundationforpuertorico.org/wp-content/uploads/2023/05/state_of_housing.pdf',
    'Estudios Técnicos 2019': 'https://www.estudiostecnicos.com/projects/act2022update2019/2019-Summary-results.pdf',
    'DDEC': rows[0]['source'].split('#')[0],
    'GAO': 'https://www.gao.gov/assets/890/883325.pdf',
    'CPI 2022': 'https://periodismoinvestigativo.com/en/2022/12/a-nightmare-for-puerto-ricans-to-find-a-home-while-others-accumulate-properties/',
    'CPI 2024': 'https://periodismoinvestigativo.com/2024/08/irregularidades-donativos-beneficiarios-ley22-sin-fines-de-lucro/',
    'IRS': 'https://www.irs.gov/businesses/moving-to-or-from-a-united-states-us-territorypossession',
    'DDEC 2026-004': 'https://docs.pr.gov/files/DDEC/Aviso%20Pu%CC%81blico/Informative%20Bulletin%20DDEC%20NO.%202026-004%20Final.pdf#page=1',
    'DDEC 2026-001': 'https://docs.pr.gov/files/DDEC/Aviso%20Pu%CC%81blico/Carta%20Circular%20DDEC%20N%C3%9AM.%202026-001%20%28OIN%29%20Donaciones%20IRI%20-%201.12.26.pdf',
    '38-2026': 'https://www.lexjuris.com/lexlex/Leyes2026/lexl2026038.htm',
    '60-2019': 'https://www.lexjuris.com/lexlex/Leyes2019/lexl2019060.htm',
    'DDEC 2023–24': 'https://senado.pr.gov/document_vault/informes_agencia/DDEC---Informe-Anual-de-Incentivos-Ley-60-AF-2023--2024.pdf',
    'DDEC FY 2026': 'https://senado.pr.gov/document_vault/informes_agencia/DDEC---Informe-Anual-de-Incentivos-2026---Ley-60-2019.pdf',
}
es = {}
parts = []


def tr(en, spanish):
    es[en] = spanish
    return escape(en, quote=False)


def cite(*items):
    links = []
    for item in items:
        key, _, page = item.partition('|')
        url = sources[key] + ('#page=' + page if page else '')
        links.append(f'<a href="{url}">{key}' + (f' · PDF {page}' if page else '') + '</a>')
    parts.append('<div class="refs">' + ' · '.join(links) + '</div>')


def paragraph(en, spanish, *refs):
    parts.append('<p>' + tr(en, spanish) + '</p>')
    if refs:
        cite(*refs)


icons = {
    'jobs': 'M3 7h18v14H3z M8 7V3h8v4 M3 12l9 2 9-2 M12 12v4',
    'pay': 'M2 5h20v14H2z M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0 M5 12h1 M18 12h1',
    'homes': 'M2 11 12 2l10 9 M5 9v12h5v-7h4v7h5V9',
    'people': 'M3 6h16l-4-4 M19 6l-4 4 M21 18H5l4-4 M5 18l4 4',
    'ownership': 'M3 10l2-7h14l2 7 M3 10q3 5 6 0 3 5 6 0 3 5 6 0 M5 12v9h14v-9 M10 21v-6h4v6',
    'tax': 'M5 2h14v20l-3-2-4 2-4-2-3 2z M9 7h6 M9 11h6 M9 15h3',
    'giving': 'M12 21 3 12C-2 5 7-2 12 6 17-2 26 5 21 12Z',
    'impact': 'M12 3v18 M6 21h12 M3 6h18 M6 6l-4 9h8z M18 6l-4 9h8z',
}


def glyph(key):
    return ('<svg aria-hidden="true" viewBox="0 0 24 24" fill="none" stroke="currentColor" '
            f'stroke-width="1.8" stroke-linejoin="round" stroke-linecap="round"><path d="{icons[key]}"/></svg>')


def section(anchor, en, spanish):
    mark = '<div class="topic-icon">'+glyph(anchor)+'</div>' if anchor in icons else ''
    parts.append(f'</section><section id="{anchor}">{mark}<h2>{tr(en, spanish)}</h2>')


def chart(measure, en, spanish):
    series = sorted((r for r in rows if r['measure'] == measure), key=lambda r: r['year'])
    assert [r['year'] for r in series] == data['years']
    high = max(r['value'] for r in series)
    parts.append('<figure><figcaption>' + tr(en, spanish) + '</figcaption>')
    parts.append('<div class="years">')
    for r in series:
        year, value = r['year'], r['value']
        unit = '$' if r['unit'] == 'USD' else ''
        parts.append(f'<div class="column"><strong>{unit}{value:,}</strong>'
                     f'<i aria-hidden="true" style="height:{value/high:.5%}"></i><span>{year}</span></div>')
    parts.append('</div>')
    parts.append(f'<a class="ref" href="{series[0]["source"]}">DDEC · {series[0]["source_locator"]}</a></figure>')


# Reuse the Observatory report navigation, including its current shared asset versions.
shell = (site / 'inflation.html').read_text('utf8')
head = shell.split('  <a href="#headline">')[0]
head = head.replace('Knowledge Area · Inflation', tr('Knowledge Area · Act 60', 'Área de conocimiento · Ley 60'))
head = head.replace('Prices in Puerto Rico and the United States, a five-year projection and what it means for families',
                    tr('Export services and resident investors', 'Servicios de exportación e inversionistas residentes'))
desc = head.split('name="description" content="')[1].split('"')[0]
head = head.replace(desc, tr('Jobs, pay, taxes, property purchases and donations under Acts 20, 22 and 60 in Puerto Rico.',
                             'Empleos, salarios, contribuciones, compras de propiedades y donativos bajo las leyes 20, 22 y 60 en Puerto Rico.'))
head = head.replace('inflation.css?v=4', 'act60.css?v=5').replace('"inflation"', '"act60"')
head = head.replace('i18n.js?v=76', 'i18n.js?v=81')
parts.append(head)
for anchor, en, spanish in [('headline','Overview','Resumen'),('jobs','1 · Jobs','1 · Empleo'),
                            ('pay','2 · Wages','2 · Salarios'),('homes','3 · Housing','3 · Vivienda'),
                            ('people','4 · Migration','4 · Migración'),('ownership','5 · Ownership','5 · Titularidad'),
                            ('tax','6 · Taxes','6 · Contribuciones'),('giving','7 · Donations','7 · Donativos'),
                            ('impact','8 · Net impact','8 · Impacto neto'),
                            ('rules','Eligibility','Elegibilidad'),('sources','Data and sources','Datos y fuentes')]:
    parts.append(f'<a href="#{anchor}">{tr(en, spanish)}</a>')
parts.append('</nav><main class="page act"><div class="note caution review-note" role="note" data-ka-note></div>')
parts.append('<section class="hero" id="headline"><div class="eyebrow">' + tr('Puerto Rico · Acts 20 and 22', 'Puerto Rico · Leyes 20 y 22') + '</div>')
parts.append('<h1>' + tr('Act 60 in Puerto Rico', 'Ley 60 en Puerto Rico') + '</h1>')
# DDEC FY 2026, Annex A, figures A-1 and A-2, approved series only.
approvals = [(2020,0,0),(2021,204,1209),(2022,746,978),(2023,483,532),
             (2024,667,577),(2025,1065,387),(2026,507,367)]
assert tuple(map(sum,zip(*(row[1:] for row in approvals)))) == (3672,4050)
paragraph('In 2025, Puerto Rico approved 1,452 new decrees across two Act 60 programs. Export services accounted for 1,065 approvals, the highest annual count since 2020. Individual investors accounted for 387.',
          'En 2025, Puerto Rico aprobó 1,452 decretos nuevos entre dos programas de la Ley 60. La exportación de servicios alcanzó su cifra anual más alta desde 2020 con 1,065 aprobaciones. Los inversionistas individuales recibieron 387.')
parts.append('<h2>'+tr('New decrees approved by calendar year','Decretos nuevos aprobados por año natural')+'</h2>')
parts.append('<div class="series-key"><span>'+tr('Export services','Exportación de servicios')+'</span><span>'+
             tr('Individual investors','Inversionistas individuales')+'</span></div>')
ceiling = max(x+y for _, x, y in approvals)
parts.append('<div class="years approvals">')
for year, export, investor in approvals:
    partial = ' partial' if year == 2026 else ''
    parts.append(f'<div class="column{partial}"><strong>{export+investor:,}</strong>'
                 f'<i aria-hidden="true" class="investor" style="height:{investor/ceiling:.5%}"></i>'
                 f'<i aria-hidden="true" style="height:{export/ceiling:.5%}"></i><span>{year}</span></div>')
parts.append('</div><p class="period">'+tr('2026 covers January through July only.','2026 incluye solo enero a julio.')+'</p>')
parts.append('<details><summary>'+tr('Annual totals by program','Totales anuales por programa')+'</summary>')
parts.append('<table id="approvals"><thead><tr>'+''.join('<th scope="col">'+label+'</th>' for label in
             [tr('Year','Año'),tr('Export services','Exportación de servicios'),tr('Individual investors','Inversionistas individuales'),'Total'])+'</tr></thead><tbody>')
for year, export, investor in approvals:
    period = '<br>'+tr('Jan–Jul','Ene–jul') if year == 2026 else ''
    parts.append(f'<tr><th scope="row">{year}{period}</th>')
    for count in (export, investor):
        parts.append(f'<td>{count:,}</td>')
    parts.append(f'<td><strong>{export+investor:,}</strong></td></tr>')
parts.append('</tbody></table></details>')
cite('DDEC FY 2026|16','DDEC FY 2026|17')
paragraph('The 2020 zero covers the Incentives Portal only. Earlier systems still had pending cases.',
          'El cero de 2020 corresponde solo al Portal de Incentivos. Ese año aún había trámites pendientes en sistemas anteriores.', 'DDEC 2023–24|33','DDEC 2023–24|34','DDEC FY 2026|16')
paragraph('The Department of Economic Development and Commerce (DDEC) counts approvals, including applications filed in earlier years. Recipients must still accept their decrees. The active count also reflects revocations and withdrawals.',
          'El Departamento de Desarrollo Económico y Comercio (DDEC) cuenta las aprobaciones, incluidas las de solicitudes de años anteriores. Tras la aprobación, el beneficiario debe aceptar el decreto. Las revocaciones y renuncias también afectan el total vigente.', 'DDEC FY 2026|11','DDEC 2023–24|35')
# DDEC annual report, tax years 2023 and 2024. Paired bars share a scale within each row.
def compare(en, spanish, rows, *pages):
    parts.append('<table class="paired"><caption>'+tr(en, spanish)+'</caption><thead><tr><th scope="col">'+
                 tr('Tax year','Año contributivo')+'</th><th scope="col">2023</th><th scope="col">2024</th></tr></thead><tbody>')
    for english, spanish, first, second, fmt in rows:
        parts.append('<tr><th scope="row">'+tr(english, spanish)+'</th>')
        for value in (first, second):
            parts.append(f'<td>{fmt.format(value)}<i aria-hidden="true" style="width:{value/max(first,second):.2%}"></i></td>')
        parts.append('</tr>')
    parts.append('</tbody></table>')
    cite(*(f'DDEC 2023–24|{page}' for page in pages))


section('jobs','1 · Employment at export firms','1 · Empleo en las empresas exportadoras')
paragraph('In 2024, 2,309 export firms reported 20,937 jobs. Eligible services accounted for 12,590 of those positions, or 60.1%. The annual reports include existing jobs and cover different firms each year. The difference between years cannot measure jobs created or lost because of the incentive.',
          'En 2024, 2,309 empresas exportadoras reportaron 20,937 empleos. De esos puestos, 12,590 correspondían a servicios elegibles, un 60.1%. Los informes incluyen puestos existentes y la composición de las empresas varía cada año. La diferencia entre años no mide la creación o pérdida de empleos atribuible al incentivo.')
compare('Jobs by activity','Empleos por actividad',[
    ('Distinct firms','Empresas únicas',2381,2309,'{:,}'),
    ('Eligible jobs','Empleos elegibles',16516,12590,'{:,}'),
    ('Other jobs','Otros empleos',11134,8347,'{:,}'),
    ('Total jobs','Empleos totales',27650,20937,'{:,}')],74,75,78,79)
paragraph('In each row, the longer bar marks the higher of the two values. The comparisons throughout this report pair tax years with different reporting populations.',
          'En cada fila, la barra más larga identifica el valor mayor. Las comparaciones entre los años contributivos 2023 y 2024 incluyen grupos de declarantes de distinto tamaño.')
parts.append('<h3>'+tr('Earlier employment and payroll estimates, 2020–2022','Estimados anteriores de empleo y nómina, 2020–2022')+'</h3>')
paragraph('In 2022, firms in Puerto Rico’s export services program reported 22,192 direct jobs at an average annual salary of $47,248. Estimated payroll totaled $1.05 billion.',
          'En 2022, las empresas acogidas al incentivo de exportación de servicios reportaron 22,192 empleos directos en Puerto Rico, con un salario anual promedio de $47,248 y una nómina estimada de $1,049 millones.', 'DDEC|18', 'GAO')
paragraph('The former Act 20 covers export businesses. The former Act 22 covers individual investors. Some investors own participating firms, so the employment figures for the two programs overlap.',
          'La antigua Ley 20 cubre a las empresas exportadoras y la antigua Ley 22 a los inversionistas individuales. Algunos inversionistas son dueños de empresas acogidas al incentivo de exportación, por lo que ambos programas comparten parte del empleo reportado.', 'DDEC|19')
paragraph('Between 2020 and 2022, the number of participating firms in the DDEC study rose from 1,605 to 2,725. Direct employment nearly doubled, while average annual pay rose by $4,307.',
          'Entre 2020 y 2022, el número de empresas participantes en el estudio del Departamento de Desarrollo Económico y Comercio (DDEC) pasó de 1,605 a 2,725. El empleo directo casi se duplicó y el salario anual promedio aumentó $4,307.', 'DDEC|18')
parts.append('<div class="plots">')
chart('Direct jobs','Direct jobs','Empleos directos')
chart('Mean direct salary','Average annual pay','Salario anual promedio')
chart('Implied direct payroll','Estimated annual payroll','Nómina anual estimada')
parts.append('</div>')
parts.append('<details id="employment-method"><summary>'+tr('Employment and payroll methodology','Metodología de empleo y nómina')+'</summary>')
paragraph('Direct employment covers all reported jobs at participating firms. Changes reflect both hiring and the mix of firms reporting each year. The figures do not isolate jobs attributable to the incentive. Estimated payroll equals direct jobs multiplied by average annual pay. DDEC separately estimated 51,826 indirect jobs in 2022.',
          'El empleo directo incluye los puestos reportados por las empresas participantes. La variación anual refleja tanto los cambios en el empleo de cada empresa como los cambios en el grupo de empresas que informa. Las cifras no aíslan el efecto del incentivo sobre la contratación. La nómina estimada resulta de multiplicar los empleos directos por el salario anual promedio. El DDEC estimó por separado 51,826 empleos indirectos en 2022.', 'DDEC|18')
parts.append('</details>')
parts.append('<details id="jobs2019"><summary>'+tr('Scope of the 2019 employment estimate',
             'Alcance del estimado de empleo de 2019')+'</summary>')
paragraph('Estudios Técnicos counted 8,257 direct jobs in eligible export activities. Its broader model included indirect and induced jobs, reaching 17,918 for eligible activities and 18,304 for other activities at participating firms. Comparing their sum with direct jobs in 2022 would mix different measures.',
          'Estudios Técnicos contó 8,257 empleos directos en actividades de exportación elegibles. Al incluir empleos indirectos e inducidos, estimó 17,918 en actividades elegibles y 18,304 en otras actividades de las empresas participantes. Comparar la suma con los empleos directos de 2022 mezclaría medidas distintas.',
          'Estudios Técnicos 2019|9', 'Estudios Técnicos 2019|12', 'DDEC|18')
paragraph('FPR’s housing study suggests tracking hiring and wages by beneficiary. Its five-job statement cannot be applied to every decree. DDEC specifies that the individual investor program has no job creation requirement.',
          'El estudio de vivienda de FPR propone seguir las contrataciones y los salarios por beneficiario. El requisito de cinco empleos que menciona no aplica a todos los decretos. El DDEC aclara que el programa de inversionistas individuales no exige crear empleos.',
          'FPR 2023|33', 'FPR 2023|34', 'DDEC|19')
parts.append('</details>')

section('pay','2 · Payroll and employee residence','2 · Nómina y residencia de los empleados')
paragraph('Export firms reported $1,364.6 million in wages in 2024. Eligible services accounted for $767.9 million. The wage tables group employees by activity without identifying who lived in Puerto Rico before joining the firm.',
          'Las empresas exportadoras reportaron $1,364.6 millones en salarios en 2024. Los servicios elegibles concentraron $767.9 millones. Las tablas agrupan los salarios por actividad y no identifican qué empleados ya residían en Puerto Rico al momento de la contratación.')
compare('Reported wages in millions of dollars','Salarios reportados en millones de dólares',[
    ('Eligible services','Servicios elegibles',861.5,767.9,'${:,.1f}'),
    ('Other activities','Otras actividades',741.7,596.7,'${:,.1f}'),
    ('Combined payroll','Nómina combinada',861.5+741.7,767.9+596.7,'${:,.1f}')],75,77,79,81)

section('homes','3 · Home purchases, prices and location','3 · Compras de vivienda, precios y ubicación')
paragraph('Foundation for Puerto Rico (FPR) documented 150 reported purchases at prices up to $250,000 across two price ranges in its 2023 housing study.',
          'El estudio de vivienda de Foundation for Puerto Rico (FPR) de 2023 documentó 150 compras reportadas en dos rangos de precio de hasta $250,000.', 'FPR 2023|33')
parts.append('<div class="price-bands">')
for count, band in [(70, tr('Below $120,000','Menos de $120,000')), (80, '$120,000 – $250,000')]:
    parts.append(f'<div><strong>{count}</strong><span>{band}</span><div class="units">'+
                 glyph('homes')*(count//10)+'</div></div>')
parts.append('</div>')
parts.append('<p class="ref">'+tr('Each house represents 10 reported purchases.','Cada casa representa 10 compras reportadas.')+'</p>')
cite('FPR 2023|33')
parts.append('<details><summary>'+tr('Price ranges and reporting coverage', 'Rangos de precio y cobertura de los informes')+'</summary>')
paragraph('FPR reported shares of 13.3% and 15%. The study gives an approximate count of buyers but no exact transaction total for these percentages. A buyer can purchase more than one property.',
          'FPR informó proporciones de 13.3% y 15%. El estudio indica un número aproximado de compradores, pero no precisa el total de transacciones que sirve de base para esos porcentajes. Un comprador puede adquirir varias propiedades.', 'FPR 2023|33')
parts.append('</details>')
parts.append('<h3>'+tr('Buyers, transactions and housing units', 'Compradores, transacciones y viviendas')+'</h3>')
paragraph('By December 2022, 500 beneficiaries had reported buying property since 2020. Separately, the Centro de Periodismo Investigativo (CPI) matched 301 transactions to 276 buyers or entities by name. The two counts can overlap and some purchases were commercial. The number of distinct homes remains unknown.',
          'Para diciembre de 2022, 500 beneficiarios habían informado compras de propiedades desde 2020. Por separado, el Centro de Periodismo Investigativo (CPI) vinculó 301 transacciones con 276 compradores o entidades por nombre. Los conteos pueden coincidir y hubo compras comerciales. Falta identificar cuántas viviendas distintas se compraron.', 'CPI 2022')
paragraph('In the CPI sample, 46.9% of purchases fell between $25,000 and $499,000.',
          'En la muestra del CPI, el 46.9% de las compras correspondió a propiedades de entre $25,000 y $499,000.', 'CPI 2022')
parts.append('<h3>'+tr('Property values reported by individual investors','Valor de las propiedades que declararon los inversionistas')+'</h3>')
paragraph('For tax year 2024, Act 22 investors reported $8.14 billion in property across 2,858 cleaned records. The 2023 report covered 3,662 records and $12.61 billion. The reporting population changed. These totals measure declared property value and cannot establish how many homes investors bought or how prices changed.',
          'En el año contributivo 2024, los inversionistas de la Ley 22 declararon propiedades por $8,140 millones en 2,858 registros depurados. En 2023, el DDEC contabilizó $12,610 millones en 3,662 registros. La cobertura varió entre años. El valor declarado de las propiedades no permite calcular cuántas viviendas compraron los inversionistas ni cómo cambiaron los precios.', 'DDEC 2023–24|82','DDEC 2023–24|85')
parts.append('<details id="scenario"><summary>'+tr('FPR’s 0.3% housing inventory scenario', 'El escenario de FPR del 0.3% del inventario de viviendas')+'</summary>')
paragraph('FPR extrapolated from incomplete filings. Its scenario assumed roughly 2,200 purchases below $250,000 and another 3,500 above that price. The authors estimated a share of about 0.3% of all housing units. These are assumptions about unobserved purchases. They cannot tell us the share of sales in a neighborhood in a given year.',
          'FPR hizo una proyección a partir de informes incompletos. Su escenario supuso unas 2,200 compras por debajo de $250,000 y otras 3,500 por encima. Los autores estimaron que representarían cerca del 0.3% del inventario de viviendas. El escenario incluye compras sin verificar y no permite calcular la proporción de ventas en un barrio durante un año.', 'FPR 2023|33')
parts.append('</details>')
parts.append('<h3>'+tr('Geographic concentration of investor residences', 'Concentración geográfica de las residencias de inversionistas')+'</h3>')
paragraph('FPR highlights Dorado, Condado, Palmas del Mar, Guaynabo, Isla Verde and Old San Juan. The authors expect a limited islandwide effect but allow for local price pressure. Municipal officials interviewed by GAO disagreed about the competition for homes. Neither source measures how much prices changed because of Act 60.',
          'FPR destaca Dorado, Condado, Palmas del Mar, Guaynabo, Isla Verde y el Viejo San Juan. Los autores prevén un efecto limitado en Puerto Rico en conjunto, aunque los precios podrían subir en zonas específicas. Los funcionarios municipales que entrevistó la GAO difirieron sobre la competencia por viviendas. Ninguna de las dos fuentes mide cuánto cambiaron los precios por la Ley 60.', 'FPR 2023|33','FPR 2023|34','GAO')
parts.append('<h3>'+tr('Home values and household borrowing capacity', 'Valor de la vivienda y capacidad de financiamiento')+'</h3>')
housing = json.loads((site / 'data/housing_series.json').read_text('utf8'))
metrics = {v['key']: dict(zip(housing['geo']['names'], v['years']['2024'], strict=True))
           for v in housing['vars'] if v['key'] in ('max_affordable_loan', 'median_home_value', 'median_gross_rent')}
loans, values = metrics['max_affordable_loan'], metrics['median_home_value']
gap = values['Puerto Rico'] - loans['Puerto Rico']
rents = metrics['median_gross_rent']
rent_label = tr('Median monthly gross rent','Alquiler bruto mensual mediano')
paragraph(f'In 2020–2024, median monthly gross rent in Puerto Rico was ${rents["Puerto Rico"]:,.0f}. Median home value exceeded estimated borrowing capacity for a median-income household by ${gap:,.0f}. The five municipalities below include the areas FPR identified. These figures describe the broader housing market across each municipality.',
          f'En el período 2020–2024, el alquiler bruto mensual mediano en Puerto Rico fue de ${rents["Puerto Rico"]:,.0f}. El valor mediano de la vivienda superó por ${gap:,.0f} el préstamo estimado al alcance de un hogar con el ingreso mediano. La gráfica presenta los cinco municipios que incluyen las zonas identificadas por FPR. Las cifras describen el mercado de vivienda de cada municipio en su conjunto.')
loan_label = tr('Estimated loan capacity','Préstamo estimado al alcance del hogar')
value_label = tr('Median home value','Valor mediano de la vivienda')
parts.append('<div class="loan-key"><span>'+loan_label+'</span><span>'+value_label+'</span></div>')
parts.append('<div class="loan-plot">')
for name in ('Puerto Rico','Carolina','Dorado','Guaynabo','Humacao','San Juan'):
    parts.append(f'<div class="loan-row"><b>{name}</b><div>')
    for amount, label in [(loans[name], loan_label), (values[name], value_label)]:
        assert 0 <= amount <= 250000
        parts.append(f'<div class="loan-line"><i aria-hidden="true" style="width:{amount/250000:.3%}"></i>'
                     f'<span class="loan-label">{label}</span><span>${amount:,.0f}</span></div>')
    parts.append('</div></div>')
parts.append('</div>')
paragraph('2020–2024 American Community Survey, tables B19013, B25064 and B25077. Bars run from $0 to $250,000. Owners estimated their home values. The loan model uses a 30-year term at 5%, reserving 30% of income for housing and about 78% of that budget for principal and interest. It excludes a down payment. Sampling uncertainty is not shown.',
          'Encuesta sobre la Comunidad de 2020 a 2024, tablas B19013, B25064 y B25077. Las barras van de $0 a $250,000. Los dueños estimaron el valor de sus viviendas. El modelo usa un préstamo a 30 años al 5%, con el 30% del ingreso para vivienda y cerca del 78% de ese presupuesto para principal e intereses. Excluye el pronto. No se muestran los márgenes de error.')
parts.append('<div class="refs"><a href="housing.html#afford">'+tr('Housing study and method','Estudio de vivienda y método')+
             '</a> · <a href="data/housing_series.json">'+tr('Municipal data (JSON)','Datos municipales (JSON)')+'</a></div>')
parts.append('<details><summary>'+tr('Housing figures for all 78 municipalities','Datos de vivienda de los 78 municipios')+'</summary>')
parts.append('<div class="scroll" tabindex="0"><table id="housing-comparison"><thead><tr><th scope="col">'+
             tr('Municipality','Municipio')+f'</th><th scope="col">{loan_label}</th><th scope="col">{value_label}</th><th scope="col">{rent_label}</th></tr></thead><tbody>')
for name in housing['geo']['names']:
    if name != 'Puerto Rico':
        parts.append(f'<tr><th scope="row">{escape(name)}</th><td>${loans[name]:,.0f}</td><td>${values[name]:,.0f}</td><td>${rents[name]:,.0f}</td></tr>')
parts.append('</tbody></table></div></details>')
parts.append('<details><summary>'+tr('Geographic scope of the estimates', 'Alcance geográfico de los estimados')+'</summary>')
paragraph('A share of Puerto Rico’s housing stock and a share of annual neighborhood sales measure different things. The latter requires verified purchases by beneficiaries and all residential sales in the same place and year. The published figures do not provide that breakdown.',
          'La proporción del inventario de viviendas de Puerto Rico y la proporción de las ventas anuales de un barrio miden fenómenos distintos. Para calcular la segunda se necesitan las compras verificadas de beneficiarios y el total de ventas residenciales del mismo barrio y año. Las cifras publicadas carecen de ese desglose.')
parts.append('</details>')

section('people','4 · Migration and return to Puerto Rico','4 · Migración y retorno a Puerto Rico')
parts.append('<div class="spotlight"><div class="dots" aria-hidden="true">'+
             '<i></i>'*57+'<b></b>'*43+'</div><div><strong>57%</strong>')
paragraph('Among the 2021 investors whose prior state GAO could identify, 57% came from California, Florida, New York or Texas. About 17% of investor recipients averaged at least $1 million in adjusted gross income over the five years before moving.',
          'Entre los inversionistas de 2021 cuyo estado de procedencia pudo identificar la GAO, el 57% vino de California, Florida, Nueva York o Texas. Cerca del 17% de los beneficiarios promedió al menos $1 millón de ingreso bruto ajustado en los cinco años anteriores a la mudanza.', 'GAO')
parts.append('</div></div>')
paragraph('The federal data identify the prior state of residence. They do not distinguish returning residents from first-time arrivals or establish the share of export firms already owned by local residents.',
          'Los datos federales identifican el estado de procedencia. No distinguen a quienes regresaron a Puerto Rico de quienes llegaron por primera vez ni indican qué proporción de las empresas exportadoras ya pertenecía a residentes locales.', 'GAO','DDEC|20')

paragraph('A prior address in a US state can correspond to a first move or a return. Measuring returns attributable to the incentive requires both earlier ties to Puerto Rico and evidence of the reasons for moving.',
          'Una dirección previa en Estados Unidos puede corresponder tanto a una primera mudanza como a un regreso. Para atribuir el retorno al incentivo hacen falta el historial de residencia en Puerto Rico y los motivos de la mudanza.', 'GAO')
section('ownership','5 · Local business ownership','5 · Empresas de propietarios locales')
parts.append('<div class="spotlight"><div class="share-ring"><strong>69.6%</strong></div><div>')
paragraph('In 2024, 69.6% of investor records indicated business activity in Puerto Rico. Investors reported 3,505 businesses. These records describe investor holdings. They do not identify how many export firms belonged to residents before the program.',
          'En 2024, el 69.6% de los registros de inversionistas indicó tener negocios en Puerto Rico. Los inversionistas declararon 3,505 negocios. Este inventario describe sus participaciones y no identifica cuántas empresas exportadoras pertenecían a residentes de Puerto Rico antes de acogerse al programa.', 'DDEC 2023–24|87')
parts.append('</div></div>')
compare('Individual investor filings','Informes de inversionistas individuales',[
    ('Cleaned records','Registros depurados',3662,2858,'{:,}'),
    ('Businesses in Puerto Rico','Negocios en Puerto Rico',4098,3505,'{:,}'),
    ('Local spending (millions)','Gasto local (millones)',846.8,612.8,'${:,.1f}')],82,85,87)
paragraph('In 2024, median reported income was approximately $383,985. The largest wealth group, 43% of records in the distribution, reported between $1 million and $5 million.',
          'En 2024, la mediana del ingreso declarado fue de aproximadamente $383,985. El grupo más numeroso en la distribución de patrimonio, con un 43%, declaró entre $1 millón y $5 millones.', 'DDEC 2023–24|86')
compare('Investor income in billions of dollars','Ingresos de inversionistas en miles de millones de dólares',[
    ('Total reported income','Ingreso total declarado',17.42,17.86,'${:.2f}'),
    ('Exempt income','Ingreso exento',14.69,16.39,'${:.2f}'),
    ('Nonexempt income','Ingreso no exento',2.74,1.47,'${:.2f}')],82,85)
paragraph('The report presents income in rounded figures. The 2023 components differ from the published total by $10 million.',
          'Las cifras redondeadas de ingreso exento y no exento de 2023 suman $10 millones más que el total publicado.', 'DDEC 2023–24|82')

section('tax','6 · The 4% rate and reported taxes','6 · La tasa del 4% y las contribuciones reportadas')
paragraph('In 2024, export firms reported $176.2 million in income tax on $4.93 billion in eligible net income. The effective rate was about 3.6%. The annual report gives the tax reported by firms. It contains no separate Treasury cash collection figure for the 4% rate.',
          'En 2024, las empresas exportadoras declararon $176.2 millones en contribución sobre ingresos por $4,930 millones de ingreso neto elegible. La tasa efectiva fue de aproximadamente 3.6%. El informe recoge la contribución declarada por las empresas. El recaudo en efectivo de Hacienda a la tasa del 4% no aparece desglosado.', 'DDEC 2023–24|81')
parts.append('<h3>'+tr('Fiscal estimates for export firms, 2020–2022','Estimados fiscales de las empresas exportadoras, 2020–2022')+'</h3>')
parts.append('<div class="plots"><div>')
paragraph('DDEC estimates $418.3 million in fiscal benefits associated with export firms in 2022. Corporate income tax accounted for 42.8% of that total. The balance includes personal income, sales, municipal and property taxes. The published table does not separate receipts collected at the 4% rate.',
          'El DDEC estimó en $418.3 millones los beneficios fiscales asociados a las empresas exportadoras en 2022. La contribución sobre ingresos corporativos representó el 42.8% del total. El resto corresponde a contribuciones individuales, sobre ventas, municipales y sobre la propiedad. La tabla publicada no desglosa los recaudos a la tasa del 4%.', 'DDEC|18')
parts.append('</div>')
chart('Corporate income tax','Corporate income tax','Contribución corporativa sobre ingresos')
parts.append('</div>')
parts.append('<h3>'+tr('Of every $100 in estimated fiscal benefits from exporters',
                      'De cada $100 de beneficio fiscal estimado de las empresas exportadoras')+'</h3>')
paragraph('Each strip represents one year’s total. Corporate income tax fills the solid part. The striped part covers the rest. The split shows composition, not a tax rate.',
          'Cada franja representa el total de un año. La parte sólida indica la contribución corporativa y las rayas indican el resto. La división muestra la composición del total, no una tasa contributiva.')
for year in data['years']:
    values = {r['measure']:r['value'] for r in rows if r['year']==year}
    share = values['Corporate income tax']/values['Total fiscal benefits including corporate tax']
    parts.append(f'<div class="split"><strong>{year}</strong><div aria-hidden="true"><i style="width:{share:.5%}"></i></div>'
                 f'<span>{tr(f"${share*100:.2f} corporate", f"${share*100:.2f} corporativa")}</span></div>')
cite('DDEC|18')
paragraph('For investors, Hacienda estimated $637 million in forgone revenue in 2022 using ordinary rates and unchanged income. DDEC estimated $184.4 million using a hypothetical 4% rate on exempt investment income. Neither calculation tells us who would have moved here anyway.',
          'Para los inversionistas, con las tasas ordinarias y sin cambiar el ingreso, Hacienda estimó que dejó de recibir $637 millones en 2022. El DDEC estimó $184.4 millones al aplicar una tasa hipotética del 4% al ingreso de inversión exento. Ningún cálculo identifica a quienes se habrían mudado de todos modos.', 'GAO','DDEC|21')
parts.append('<details><summary>'+tr('Reconciliation of published totals','Conciliación de los totales publicados')+'</summary>')
paragraph('Investor taxes in 2022 add up to $143,949,088 + $32,894,480 + $24,563,765 = $201,407,333. DDEC prints one dollar less. Despite the donations row, the tax lines alone account for the total. For exporters the five tax lines total $418,318,308, or $188 below the published total. The table retains the published figures.',
          'Las contribuciones de inversionistas en 2022 suman $143,949,088 + $32,894,480 + $24,563,765 = $201,407,333. El DDEC publica un dólar menos. Aunque aparece un renglón de donativos, las contribuciones por sí solas explican el total. Para exportadores, los cinco renglones suman $418,318,308, o $188 menos que el total publicado. La tabla conserva las cifras publicadas.', 'DDEC|21','DDEC|18')
parts.append('</details>')

section('giving','7 · Donations and recipient organizations','7 · Donativos y organizaciones receptoras')
paragraph('Individual investors reported $67.7 million in donations across 2023 and 2024. The median positive donation was $10,000 in both years. The annual tables do not identify recipients or the communities where they delivered services.',
          'Los inversionistas individuales reportaron $67.7 millones en donativos entre 2023 y 2024. La mediana de los donativos positivos fue de $10,000 en ambos años. Las tablas anuales no identifican las entidades receptoras ni las comunidades donde prestaron servicios.')
compare('Donations reported by investors','Donativos declarados por inversionistas',[
    ('Donations (millions)','Donativos (millones)',34.2,33.5,'${:.1f}'),
    ('Records with donations','Registros con donativos',2734,2365,'{:,}')],84,87)
parts.append('<h3>'+tr('Earlier series and identified recipients, 2020–2022','Serie anterior y entidades identificadas, 2020–2022')+'</h3>')
parts.append('<div class="plots">')
chart('Reporting donors','Investors reporting donations','Inversionistas que informaron donativos')
chart('Reported donations','Reported donations','Donativos informados')
parts.append('</div>')
paragraph('In 2022, investors reported $10.74 million in donations. CPI identified about $9.2 million across more than 300 recipients on a DDEC list. The two sources differ by about $1.54 million. The published records do not explain the difference.',
          'En 2022, los inversionistas reportaron $10.74 millones en donativos. El CPI identificó unos $9.2 millones distribuidos entre más de 300 entidades en una lista del DDEC. Los registros publicados no explican la diferencia de aproximadamente $1.54 millones entre ambas fuentes.', 'CPI 2024','DDEC|21')
paragraph('DDEC lists Boys & Girls Club (8.8%) and the Act 20/22 Foundation (6.4%) as the largest recipients in 2022. Some older decrees have no donation requirement. Dividing donors by all decree holders would misstate compliance.',
          'Según el DDEC, Boys & Girls Club (8.8%) y Act 20/22 Foundation (6.4%) recibieron las mayores proporciones en 2022. Algunos decretos anteriores no exigen donativos. Dividir los donantes entre todos los beneficiarios daría una medida errónea del cumplimiento.', 'DDEC|19','CPI 2024')

section('impact','8 · Net economic impact','8 · Impacto económico neto')
paragraph('For 2024, DDEC estimated $1.28 billion in tax benefits to export firms, including $1.22 billion in income tax benefits. Eligible activities generated $767.9 million in reported wages. Payroll measures compensation to workers. The tax benefit estimates savings to firms. Subtracting one from the other would mix two different measures.',
          'Para 2024, el DDEC estimó en $1,280 millones los beneficios contributivos de las empresas exportadoras. De esa suma, $1,220 millones correspondieron a la contribución sobre ingresos. La nómina elegible ascendió a $767.9 millones. La nómina mide los salarios de los trabajadores y el beneficio contributivo estima el ahorro de las empresas. Restar una cifra de la otra mezclaría dos medidas distintas.', 'DDEC 2023–24|79','DDEC 2023–24|81')
compare('Estimated tax benefits to export firms in millions of dollars','Beneficios contributivos estimados de las empresas exportadoras en millones de dólares',[
    ('Income tax benefit','Beneficio sobre ingresos',1360,1220,'${:,}'),
    ('Municipal tax benefit','Beneficio municipal',36.8,52.2,'${:.1f}'),
    ('Property tax benefit','Beneficio sobre propiedad',5.3,3.9,'${:.1f}'),
    ('Published total','Total publicado',1410,1280,'${:,}')],77,81)
paragraph('DDEC publishes rounded totals. A net return estimate requires a comparable group of firms and households without the incentives, along with changes in tax receipts, public costs and activity displaced elsewhere in Puerto Rico. The annual filings alone establish neither a net gain nor a net loss.',
          'El DDEC publica totales redondeados. Para estimar el rendimiento neto se necesita comparar empresas y hogares similares con y sin incentivos y medir los cambios en recaudos, costos públicos y actividad desplazada dentro de Puerto Rico. Los informes anuales por sí solos no permiten determinar si el saldo fue positivo o negativo.', 'DDEC 2023–24|81','GAO')
section('rules','Eligibility and tax benefits by program', 'Requisitos y beneficios contributivos por programa')
for en, spanish, body, translation, refs in [
    ('Export services · Act 20','Servicios de exportación · Ley 20',
     'Existing residents can own qualifying businesses serving outside markets from Puerto Rico. The 4% rate applies to eligible net income. Distributions of exempt earnings generally qualify for a full Puerto Rico dividend exemption.',
     'Quienes ya residen aquí pueden ser dueños de negocios elegibles que prestan servicios desde Puerto Rico a mercados externos. El 4% aplica al ingreso neto elegible. Las distribuciones de ganancias exentas generalmente gozan de exención total sobre dividendos en Puerto Rico.', ['60-2019','DDEC|18']),
    ('Individual investors · Act 22','Inversionistas individuales · Ley 22',
     'Applications through 2026 generally retain a 100% Puerto Rico exemption through 2035 on qualifying interest, dividends and gains from appreciation after the move. Wages fall outside it. Applicants must have lived outside Puerto Rico throughout January 17, 2006 to January 17, 2012.',
     'Las solicitudes hasta 2026 generalmente conservan hasta 2035 la exención del 100% en Puerto Rico sobre intereses, dividendos y ganancias elegibles por apreciación posterior a la mudanza. Los salarios quedan fuera. Se exige haber vivido fuera de Puerto Rico durante todo el período del 17 de enero de 2006 al 17 de enero de 2012.', ['38-2026','DDEC 2026-004']),
    ('Applications filed from 2027 onward', 'Solicitudes radicadas a partir de 2027',
     'For applications starting in 2027, the preferential rate generally becomes 4% through 2055 where ordinary tax would be higher. Applicants must have been nonresidents for the six years immediately before moving. Earlier holders may request an extension that changes their rate.',
     'Para solicitudes desde 2027, la tasa preferencial generalmente será del 4% hasta 2055 cuando la tasa ordinaria sea mayor. Se exigen seis años de no residencia inmediatamente antes de la mudanza. Quienes tengan decretos anteriores pueden pedir una extensión que modifica su tasa.', ['38-2026','DDEC 2026-004']),
    ('Tax residence and homeownership', 'Residencia contributiva y compra de vivienda',
     'For federal purposes, 183 days is one way to meet the presence test. Tax home and closer connection tests also apply. Under current investor rules, renting alone is insufficient. Investors must buy a principal home from an unrelated seller within two years of receiving the decree and maintain qualifying ownership. Older terms vary.',
     'Para fines federales, 183 días es una forma de cumplir con la presencia física. También aplican las pruebas de domicilio tributario y vínculo más estrecho. Bajo las reglas actuales para inversionistas, alquilar no basta. Se exige comprar la residencia principal a una parte no relacionada dentro de dos años de recibir el decreto y mantener la titularidad requerida. Los decretos anteriores varían.', ['IRS','38-2026','DDEC 2026-004']),
    ('Allocation of annual contributions', 'Distribución de las aportaciones anuales',
     'Of the $10,000 annual Act 60 minimum, $5,000 supports approved child poverty organizations, at least $2,500 goes to the Social Equality Fund where applicable and the balance goes to eligible nonprofits. Some older decrees require $5,000.',
     'Del mínimo anual de $10,000 de la Ley 60, se destinan $5,000 a entidades autorizadas que combaten la pobreza infantil, al menos $2,500 al Fondo Especial para la Igualdad Social cuando aplica y el resto a entidades sin fines de lucro elegibles. Algunos decretos anteriores requieren $5,000.', ['DDEC 2026-001','CPI 2024'])]:
    parts.append('<details><summary>'+tr(en,spanish)+'</summary>')
    paragraph(body,translation,*refs)
    parts.append('</details>')
section('sources','Data and sources','Datos y fuentes')
paragraph('Evidence reviewed December 18, 2026. DDEC covers approvals through July 2026 and economic activity through tax year 2024. The 2020–2022 evaluation and annual filings differ in scope and are displayed separately.',
          'Fuentes revisadas el 18 de diciembre de 2026. El DDEC cubre aprobaciones hasta julio de 2026 y actividad económica hasta el año contributivo 2024. Las series de la evaluación de 2020–2022 y de los informes anuales se presentan por separado debido a diferencias de cobertura.', 'DDEC','DDEC 2023–24|74','DDEC FY 2026|16')
paragraph('Foundation for Puerto Rico · PR Data Observatory · Act 60, December 2026. Employment and fiscal charts use DDEC’s 2024 evaluation of 2020–2022. The FY 2026 report tracks applications and defers economic results. No margins of error are supplied for these tables.',
          'Foundation for Puerto Rico · Observatorio de Datos de Puerto Rico · Ley 60, diciembre de 2026. Las gráficas de empleo y contribuciones usan la evaluación de 2024 del DDEC para 2020–2022. El informe del año fiscal 2026 presenta solicitudes y deja los resultados económicos para después. Las tablas no indican márgenes de error.', 'DDEC','DDEC FY 2026|8')
parts.append('<details><summary>'+tr('DDEC indicators by year','Indicadores del DDEC por año')+'</summary>')
labels = [
    ('Export decree holders','Titulares de decretos de exportación'), ('Direct jobs','Empleos directos'),
    ('Average annual pay','Salario anual promedio'), ('Estimated indirect jobs','Empleos indirectos estimados'),
    ('Corporate income tax','Contribución corporativa sobre ingresos'),
    ('Estimated fiscal benefits of exports','Beneficios fiscales estimados de exportación'),
    ('Investor decrees','Decretos de inversionistas'), ('Investors reporting donations','Inversionistas que informaron donativos'),
    ('Reported donations','Donativos informados'), ('Estimated annual payroll','Nómina anual estimada')]
parts.append('<div class="scroll" tabindex="0"><table><thead><tr><th scope="col">'+tr('Indicator','Indicador')+'</th>')
parts.extend(f'<th scope="col">{year}</th>' for year in data['years'])
parts.append('</tr></thead><tbody>')
measures = ['Decree holders', 'Direct jobs', 'Mean direct salary', 'Indirect jobs', 'Corporate income tax',
            'Total fiscal benefits including corporate tax', 'Decrees', 'Reporting donors', 'Reported donations',
            'Implied direct payroll']
assert set(measures) == {r['measure'] for r in rows}
for measure, label in zip(measures, labels, strict=True):
    series = sorted((r for r in rows if r['measure']==measure),key=lambda r:r['year'])
    parts.append(f'<tr><th scope="row"><a href="{series[0]["source"]}">{tr(*label)}</a></th>')
    for r in series:
        unit = '$' if r['unit']=='USD' else ''
        parts.append(f'<td>{unit}{r["value"]:,}</td>')
    parts.append('</tr>')
parts.append('</tbody></table></div></details>')
parts.append('<p><a href="data/act60.json">'+tr('Open the 30 DDEC observations and references (JSON)','Abrir las 30 observaciones del DDEC y referencias (JSON)')+'</a></p>')
parts.append('</section></main>')
parts.append('<script src="js/core/knowledge.js' + shell.split('<script src="js/core/knowledge.js')[1].replace('<script src="js/inflation.js?v=3"></script>',''))
(site/'act60.html').write_text('\n'.join(parts), encoding='utf8', newline='\n')
Path('i18n_src/es/act60.json').write_text(json.dumps(es,ensure_ascii=False,indent=1)+'\n',encoding='utf8',newline='\n')
