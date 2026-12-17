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
    'DDEC FY 2026': 'https://senado.pr.gov/document_vault/informes_agencia/DDEC---Informe-Anual-de-Incentivos-2026---Ley-60-2019.pdf#page=8',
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


def section(anchor, en, spanish):
    parts.append(f'</section><section id="{anchor}"><h2>{tr(en, spanish)}</h2>')


def chart(measure, en, spanish):
    series = sorted((r for r in rows if r['measure'] == measure), key=lambda r: r['year'])
    assert [r['year'] for r in series] == data['years']
    high = max(r['value'] for r in series)
    parts.append('<figure><figcaption>' + tr(en, spanish) + '</figcaption>')
    for r in series:
        year, value = r['year'], r['value']
        unit = '$' if r['unit'] == 'USD' else ''
        parts.append(f'<div class="pair"><span>{year}</span><strong>{unit}{value:,}</strong></div>'
                     f'<div aria-hidden="true" class="track"><i style="width:{value/high:.5%}"></i></div>')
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
head = head.replace('inflation.css?v=4', 'act60.css?v=2').replace('"inflation"', '"act60"')
head = head.replace('i18n.js?v=76', 'i18n.js?v=77')
parts.append(head)
for anchor, en, spanish in [('headline','Overview','Resumen'),('jobs','Jobs and pay','Empleos y paga'),
                            ('tax','Taxes','Contribuciones'),('people','Who moved?','¿Quién se mudó?'),
                            ('homes','Housing purchases','Compras de vivienda'),('giving','Donations','Donativos'),
                            ('rules','Eligibility','Elegibilidad'),('sources','Data and sources','Datos y fuentes')]:
    parts.append(f'<a href="#{anchor}">{tr(en, spanish)}</a>')
parts.append('</nav><main class="page act"><div class="note caution review-note" role="note" data-ka-note></div>')
parts.append('<section class="hero" id="headline"><div class="eyebrow">' + tr('Puerto Rico · Acts 20 and 22', 'Puerto Rico · Leyes 20 y 22') + '</div>')
parts.append('<h1>' + tr('What can we measure about Act 60?', '¿Qué podemos medir sobre la Ley 60?') + '</h1>')
paragraph('Export firms reported 22,192 direct jobs in 2022. How many of those jobs would have existed without the incentive remains an open question.',
          'Las empresas exportadoras informaron 22,192 empleos directos en 2022. Queda por determinar cuántos habrían existido sin el incentivo.', 'DDEC|18', 'GAO')
paragraph('Follow two programs separately. A company can export services under the former Act 20 while its owner receives the former Act 22 investor benefit. Adding both job counts could count the same worker twice.',
          'Conviene seguir los dos programas por separado. Una empresa puede exportar servicios bajo la antigua Ley 20 y su dueño acogerse a la antigua Ley 22. Al sumar los empleos de ambos programas se podría contar dos veces a la misma persona.', 'DDEC|19')
section('jobs', 'What did export firms pay?', '¿Cuánto pagaron las empresas exportadoras?')
paragraph('Read each chart from top to bottom. Bars start at zero and the longest bar in each chart marks its highest year. The mix of participating firms changed.',
          'Lea cada gráfica de arriba abajo. Las barras parten de cero y la más larga de cada gráfica marca el año de mayor valor. Las empresas participantes cambiaron.', 'DDEC|18')
parts.append('<div class="plots">')
chart('Direct jobs','Direct jobs','Empleos directos')
chart('Mean direct salary','Average annual pay','Salario anual promedio')
chart('Implied direct payroll','Estimated annual payroll','Nómina anual estimada')
parts.append('</div>')
paragraph('Estimated payroll multiplies direct jobs by average pay in each year. The average cannot tell us the median salary or how much went to workers who already lived here. DDEC also estimated 51,826 indirect jobs in 2022. These are modeled separately.',
          'Para estimar la nómina multiplicamos los empleos directos por el salario promedio de cada año. El promedio no revela la mediana ni cuánto recibieron quienes ya vivían aquí. El DDEC también estimó por separado 51,826 empleos indirectos en 2022 mediante un modelo.', 'DDEC|18')
parts.append('<details id="jobs2019"><summary>'+tr('Why did the 2019 study count 36,222 jobs?',
             '¿Por qué el estudio de 2019 contó 36,222 empleos?')+'</summary>')
paragraph('Estudios Técnicos counted 8,257 direct jobs in eligible export activities. Its broader model included indirect and induced jobs, reaching 17,918 for eligible activities and 18,304 for other activities at participating firms. Comparing their sum with direct jobs in 2022 would mix different measures.',
          'Estudios Técnicos contó 8,257 empleos directos en actividades de exportación elegibles. Al incluir empleos indirectos e inducidos, estimó 17,918 en actividades elegibles y 18,304 en otras actividades de las empresas participantes. Comparar la suma con los empleos directos de 2022 mezclaría medidas distintas.',
          'Estudios Técnicos 2019|9', 'Estudios Técnicos 2019|12', 'DDEC|18')
paragraph('FPR’s housing study suggests tracking hiring and wages by beneficiary. Its five-job statement cannot be applied to every decree. DDEC specifies that the individual investor program has no job creation requirement.',
          'El estudio de vivienda de FPR propone seguir las contrataciones y los salarios por beneficiario. El requisito de cinco empleos que menciona no aplica a todos los decretos. El DDEC aclara que el programa de inversionistas individuales no exige crear empleos.',
          'FPR 2023|33', 'FPR 2023|34', 'DDEC|19')
parts.append('</details>')
section('tax','How much did the 4% rate bring in?', '¿Cuánto se recaudó con la tasa del 4%?')
parts.append('<div class="plots"><div>')
paragraph('DDEC reports corporate income tax for participating exporters. Its table does not isolate cash collected at exactly 4%. The 2022 total of $418.3 million in estimated fiscal benefits already includes the corporate tax, plus personal, sales, municipal and property taxes.',
          'El DDEC informa la contribución sobre ingresos de las empresas exportadoras participantes. La tabla no separa los cobros a la tasa exacta del 4%. El beneficio fiscal estimado de $418.3 millones en 2022 ya incluye esa contribución y las de individuos, ventas, municipios y propiedad.', 'DDEC|18')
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
          'Para los inversionistas, Hacienda estimó $637 millones en ingresos fiscales que dejó de recibir en 2022 al aplicar las tasas ordinarias sin cambiar el ingreso. El DDEC estimó $184.4 millones al aplicar una tasa hipotética del 4% al ingreso de inversión exento. Ningún cálculo identifica a quienes se habrían mudado de todos modos.', 'GAO','DDEC|21')
parts.append('<details><summary>'+tr('Check the tax totals','Verifique los totales contributivos')+'</summary>')
paragraph('Investor taxes in 2022 add up to $143,949,088 + $32,894,480 + $24,563,765 = $201,407,333. DDEC prints one dollar less. Despite the donations row, the tax lines alone account for the total. For exporters the five tax lines total $418,318,308, or $188 below the published total. We retain the published figures.',
          'Las contribuciones de inversionistas en 2022 suman $143,949,088 + $32,894,480 + $24,563,765 = $201,407,333. El DDEC publica un dólar menos. Aunque aparece un renglón de donativos, las contribuciones por sí solas explican el total. Para exportadores, los cinco renglones suman $418,318,308, o $188 menos que el total publicado. Conservamos las cifras publicadas.', 'DDEC|21','DDEC|18')
parts.append('</details>')
section('people','Who moved to Puerto Rico?', '¿Quién se mudó a Puerto Rico?')
paragraph('Among the 2021 investors whose prior state GAO could identify, 57% came from California, Florida, New York or Texas. About 17% of investor recipients averaged at least $1 million in adjusted gross income over the five years before moving.',
          'Entre los inversionistas de 2021 cuyo estado de procedencia pudo identificar la GAO, el 57% vino de California, Florida, Nueva York o Texas. Cerca del 17% de los beneficiarios promedió al menos $1 millón de ingreso bruto ajustado en los cinco años anteriores a la mudanza.', 'GAO')
paragraph('How many returned? These records do not separate returning residents from first arrivals. We would need prior residence histories and ownership shares to count both returnees and exporters already owned by Puerto Rico residents.',
          '¿Cuántos regresaron? Estos datos no distinguen a quienes regresaron de quienes llegaron por primera vez. Para contar a ambos grupos y a las empresas que ya pertenecían a residentes de Puerto Rico hacen falta historiales de residencia y porcentajes de participación.', 'GAO','DDEC|20')
section('homes','What does Act 60 mean for housing affordability?', '¿Cómo afecta la Ley 60 al acceso a la vivienda?')
paragraph('Foundation for Puerto Rico (FPR) identified 150 reported property purchases in two price ranges in its 2023 study. A purchase price alone cannot tell us whether a local household could afford the home.',
          'En su estudio de 2023, Foundation for Puerto Rico (FPR) identificó 150 compras informadas en dos rangos de precio. El precio por sí solo no indica si una familia del lugar podía pagar la vivienda.', 'FPR 2023|33')
parts.append('<div class="price-bands">')
for count, band in [(70, tr('Below $120,000','Menos de $120,000')), (80, '$120,000 – $250,000')]:
    parts.append(f'<div><strong>{count}</strong><span>{band}</span></div>')
parts.append('</div>')
parts.append('<details><summary>'+tr('Why show counts instead of percentages?', '¿Por qué mostramos cantidades en vez de porcentajes?')+'</summary>')
paragraph('FPR lists 13.3% and 15% alongside these counts but gives only an approximate number of buyers. One buyer may make several purchases. We cannot verify the total number of transactions behind the percentages.',
          'FPR cita 13.3% y 15% junto a estas cantidades, pero solo aproxima el número de compradores. Una persona puede hacer varias compras. No podemos verificar el total de transacciones que se usó para calcular los porcentajes.', 'FPR 2023|33')
parts.append('</details>')
parts.append('<h3>'+tr('How many distinct homes changed hands?', '¿Cuántas viviendas distintas cambiaron de dueño?')+'</h3>')
paragraph('By December 2022, 500 beneficiaries had reported buying property since 2020. Separately, the Centro de Periodismo Investigativo (CPI) matched 301 transactions to 276 buyers or entities by name. The two counts can overlap and some purchases were commercial. The number of distinct homes remains unknown.',
          'Para diciembre de 2022, 500 beneficiarios habían informado compras de propiedades desde 2020. Por separado, el Centro de Periodismo Investigativo (CPI) vinculó 301 transacciones con 276 compradores o entidades por nombre. Los conteos pueden coincidir y hubo compras comerciales. Falta identificar cuántas viviendas distintas se compraron.', 'CPI 2022')
paragraph('In the CPI sample, 46.9% of purchases fell between $25,000 and $499,000. To measure pressure on prices we would compare similar neighborhoods and track repeat sales, rents and available homes.',
          'En la muestra del CPI, el 46.9% de las compras estuvo entre $25,000 y $499,000. Para medir la presión sobre los precios compararíamos barrios similares y seguiríamos las reventas, los alquileres y las viviendas disponibles.', 'CPI 2022')
parts.append('<details id="scenario"><summary>'+tr('What does the study’s 0.3% estimate mean?', '¿Qué significa el estimado de 0.3% del estudio?')+'</summary>')
paragraph('FPR extrapolated from incomplete filings. Its scenario assumed roughly 2,200 purchases below $250,000 and another 3,500 above that price. The authors estimated a share of about 0.3% of all housing units. These are assumptions about unobserved purchases. They cannot tell us the share of sales in a neighborhood in a given year.',
          'FPR hizo una proyección a partir de informes incompletos. Su escenario supuso unas 2,200 compras por debajo de $250,000 y otras 3,500 por encima. Los autores estimaron que representarían cerca del 0.3% del inventario de viviendas. El escenario incluye compras sin verificar y no permite calcular la proporción de ventas en un barrio durante un año.', 'FPR 2023|33')
parts.append('</details>')
parts.append('<h3>'+tr('Where could local demand matter most?', '¿Dónde podría pesar más la demanda local?')+'</h3>')
paragraph('FPR highlights Dorado, Condado, Palmas del Mar, Guaynabo, Isla Verde and Old San Juan. The authors expect a limited islandwide effect but allow for local price pressure. Municipal officials interviewed by GAO disagreed about the competition for homes. Neither source measures how much prices changed because of Act 60.',
          'FPR destaca Dorado, Condado, Palmas del Mar, Guaynabo, Isla Verde y el Viejo San Juan. Los autores prevén un efecto limitado en Puerto Rico en conjunto, aunque los precios podrían subir en zonas específicas. Los funcionarios municipales que entrevistó la GAO difirieron sobre la competencia por viviendas. Ninguna de las dos fuentes mide cuánto cambiaron los precios por la Ley 60.', 'FPR 2023|33','FPR 2023|34','GAO')
parts.append('<h3>'+tr('How far could a typical household’s income go?', '¿Para cuánto alcanzaba el ingreso de un hogar típico?')+'</h3>')
housing = json.loads((site / 'data/housing_series.json').read_text('utf8'))
metrics = {v['key']: dict(zip(housing['geo']['names'], v['years']['2022'], strict=True))
           for v in housing['vars'] if v['key'] in ('max_affordable_loan', 'median_home_value')}
loans, values = metrics['max_affordable_loan'], metrics['median_home_value']
gap = values['Puerto Rico'] - loans['Puerto Rico']
paragraph(f'Across Puerto Rico, the median home value exceeded the loan a median-income household could carry by ${gap:,.0f}. Compare the five municipalities covering the places FPR named. These estimates cover entire municipalities, so they cannot isolate Act 60.',
          f'En Puerto Rico, la mediana del valor de la vivienda superaba por ${gap:,.0f} el préstamo que podía pagar un hogar con el ingreso mediano. Compare los cinco municipios donde se ubican los lugares que menciona FPR. Estos estimados abarcan municipios completos y no permiten aislar el efecto de la Ley 60.')
loan_label = tr('Estimated loan capacity','Préstamo estimado al alcance del hogar')
value_label = tr('Median home value','Valor mediano de la vivienda')
parts.append('<div class="loan-key"><span>'+loan_label+'</span><span>'+value_label+'</span></div>')
parts.append('<div class="loan-plot">')
for name in ('Puerto Rico','Carolina','Dorado','Guaynabo','Humacao','San Juan'):
    parts.append(f'<div class="loan-row"><b>{name}</b><div>')
    for amount, label in [(loans[name], loan_label), (values[name], value_label)]:
        assert 0 <= amount <= 200000
        parts.append(f'<div class="loan-line"><i aria-hidden="true" style="width:{amount/200000:.3%}"></i>'
                     f'<span class="loan-label">{label}</span><span>${amount:,.0f}</span></div>')
    parts.append('</div></div>')
parts.append('</div>')
paragraph('2018–2022 American Community Survey, tables B19013 and B25077. Bars run from $0 to $200,000. Owners estimated their home values. The loan model uses a 30-year term at 5%, reserving 30% of income for housing and about 78% of that budget for principal and interest. It excludes a down payment. Sampling uncertainty is not shown.',
          'Encuesta sobre la Comunidad de 2018 a 2022, tablas B19013 y B25077. Las barras van de $0 a $200,000. Los dueños estimaron el valor de sus viviendas. El modelo usa un préstamo a 30 años al 5%, con el 30% del ingreso para vivienda y cerca del 78% de ese presupuesto para principal e intereses. Excluye el pronto. No se muestran los márgenes de error.')
parts.append('<div class="refs"><a href="housing.html#afford">'+tr('Housing study and method','Estudio de vivienda y método')+
             '</a> · <a href="data/housing_series.json">'+tr('Municipal data (JSON)','Datos municipales (JSON)')+'</a></div>')
parts.append('<details><summary>'+tr('Compare all 78 municipalities','Comparar los 78 municipios')+'</summary>')
parts.append('<div class="scroll" tabindex="0"><table id="housing-comparison"><thead><tr><th scope="col">'+
             tr('Municipality','Municipio')+f'</th><th scope="col">{loan_label}</th><th scope="col">{value_label}</th></tr></thead><tbody>')
for name in housing['geo']['names']:
    if name != 'Puerto Rico':
        parts.append(f'<tr><th scope="row">{escape(name)}</th><td>${loans[name]:,.0f}</td><td>${values[name]:,.0f}</td></tr>')
parts.append('</tbody></table></div></details>')
parts.append('<h3>'+tr('What would settle the local question?', '¿Qué falta para medir el efecto local?')+'</h3>')
paragraph('Match deeds to investor reports, separate residential sales from commercial transactions and count resales once per sale. For each neighborhood and year, divide verified investor home purchases by all home sales. Compare cash purchases, rents, short-term rentals and available homes with similar areas before and after the purchases.',
          'Proponemos cotejar las escrituras con los informes de inversionistas, separar las ventas residenciales de las comerciales y contar cada venta una vez. Para cada barrio y año, dividiríamos las compras residenciales verificadas de inversionistas entre todas las ventas de viviendas. Compararíamos compras en efectivo, alquileres, alojamientos a corto plazo y viviendas disponibles con zonas similares antes y después de las compras.')
section('giving','How much reached nonprofits?', '¿Cuánto recibieron las organizaciones sin fines de lucro?')
parts.append('<div class="plots">')
chart('Reporting donors','Investors reporting donations','Inversionistas que informaron donativos')
chart('Reported donations','Reported donations','Donativos informados')
parts.append('</div>')
paragraph('The three years sum to $27,601,407. For 2022, CPI found about $9.2 million across more than 300 recipients in a DDEC list. That leaves about $1.54 million to reconcile with investor reports. Check filing dates, amended reports and grants through intermediaries before drawing conclusions.',
          'Los tres años suman $27,601,407. Para 2022, el CPI encontró unos $9.2 millones entre más de 300 entidades en una lista del DDEC. Quedan por conciliar unos $1.54 millones con los informes de inversionistas. Conviene cotejar las fechas, las enmiendas y los donativos mediante intermediarios.', 'CPI 2024','DDEC|21')
paragraph('DDEC lists Boys & Girls Club (8.8%) and the Act 20/22 Foundation (6.4%) as the largest recipients in 2022. Some older decrees have no donation requirement. Dividing donors by all decree holders would misstate compliance.',
          'Según el DDEC, Boys & Girls Club (8.8%) y Act 20/22 Foundation (6.4%) recibieron las mayores proporciones en 2022. Algunos decretos anteriores no exigen donativos. Dividir los donantes entre todos los beneficiarios distorsionaría el cumplimiento.', 'DDEC|19','CPI 2024')
section('rules','Who qualifies under each program?', '¿Quién cualifica bajo cada programa?')
for en, spanish, body, translation, refs in [
    ('Export services · Act 20','Servicios de exportación · Ley 20',
     'Existing residents can own qualifying businesses serving outside markets from Puerto Rico. The 4% rate applies to eligible net income. Distributions of exempt earnings generally qualify for a full Puerto Rico dividend exemption.',
     'Quienes ya residen aquí pueden ser dueños de negocios elegibles que prestan servicios desde Puerto Rico a mercados externos. El 4% aplica al ingreso neto elegible. Las distribuciones de ganancias exentas generalmente gozan de exención total sobre dividendos en Puerto Rico.', ['60-2019','DDEC|18']),
    ('Individual investors · Act 22','Inversionistas individuales · Ley 22',
     'Applications through 2026 generally retain a 100% Puerto Rico exemption through 2035 on qualifying interest, dividends and gains from appreciation after the move. Wages fall outside it. Applicants must have lived outside Puerto Rico throughout January 17, 2006 to January 17, 2012.',
     'Las solicitudes hasta 2026 generalmente conservan hasta 2035 la exención del 100% en Puerto Rico sobre intereses, dividendos y ganancias elegibles por apreciación posterior a la mudanza. Los salarios quedan fuera. Se exige haber sido no residente del 17 de enero de 2006 al 17 de enero de 2012.', ['38-2026','DDEC 2026-004']),
    ('What changes in 2027?', '¿Qué cambia en 2027?',
     'For applications starting in 2027, the preferential rate generally becomes 4% through 2055 where ordinary tax would be higher. Applicants must have been nonresidents for the six years immediately before moving. Earlier holders may request an extension that changes their rate.',
     'Para solicitudes desde 2027, la tasa preferencial generalmente será del 4% hasta 2055 cuando la tasa ordinaria sea mayor. Se exigen seis años de no residencia inmediatamente antes de la mudanza. Quienes tengan decretos anteriores pueden pedir una extensión que modifica su tasa.', ['38-2026','DDEC 2026-004']),
    ('Is six months enough? Can investors rent?', '¿Bastan seis meses? ¿Se puede alquilar?',
     'For federal purposes, 183 days is one way to meet the presence test. Tax home and closer connection tests also apply. Under current investor rules, renting alone is insufficient. Buy a principal home from an unrelated seller within two years of receiving the decree and maintain qualifying ownership. Older terms vary.',
     'Para fines federales, 183 días es una forma de cumplir con la presencia física. También aplican las pruebas de domicilio tributario y vínculo más estrecho. Bajo las reglas actuales para inversionistas, alquilar no basta. Se exige comprar la residencia principal a una parte no relacionada dentro de dos años de recibir el decreto y mantener la titularidad requerida. Los decretos anteriores varían.', ['IRS','38-2026','DDEC 2026-004']),
    ('Where does the annual contribution go?', '¿A dónde va la aportación anual?',
     'Of the $10,000 annual Act 60 minimum, $5,000 supports approved child poverty organizations, at least $2,500 goes to the Social Equality Fund where applicable and the balance goes to eligible nonprofits. Some older decrees require $5,000.',
     'Del mínimo anual de $10,000 de la Ley 60, se destinan $5,000 a entidades autorizadas que combaten la pobreza infantil, al menos $2,500 al Fondo Especial para la Igualdad Social cuando aplica y el resto a entidades sin fines de lucro elegibles. Algunos decretos anteriores requieren $5,000.', ['DDEC 2026-001','CPI 2024'])]:
    parts.append('<details><summary>'+tr(en,spanish)+'</summary>')
    paragraph(body,translation,*refs)
    parts.append('</details>')
section('sources','Data and sources','Datos y fuentes')
paragraph('Foundation for Puerto Rico · PR Data Observatory · Act 60, December 2026. Employment and fiscal charts use DDEC’s 2024 evaluation of 2020–2022. The FY 2026 report tracks applications and defers economic results. No margins of error are supplied for these tables.',
          'Foundation for Puerto Rico · Observatorio de Datos de Puerto Rico · Ley 60, diciembre de 2026. Las gráficas de empleo y contribuciones usan la evaluación de 2024 del DDEC para 2020–2022. El informe fiscal de 2026 presenta solicitudes y deja los resultados económicos para después. Las tablas no indican márgenes de error.', 'DDEC','DDEC FY 2026')
parts.append('<details><summary>'+tr('Inspect the 30 DDEC observations','Consultar las 30 observaciones del DDEC')+'</summary>')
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
