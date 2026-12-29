"""Visitor economy performance: the published outputs of FPR's VEP model.

Reads the tables behind the "VE Output" report of the VEP Model workspace in
Microsoft Fabric and writes ``site/data/visitor_economy.json``. The model is
refreshed every month in Fabric; this script copies only its final,
island-level and region-level results.

``site/data/visitor_regions.json`` is the model's estimate for each tourism
region (table ``ve_regions_yoy``, written by the model's notebook
``16_ve_regions``; HANDOFF decision 117). The script refuses it unless the
regions add up to the island's figures.

Two more files come from the same workspace, both from public sources the
model keeps up to date:

``site/data/visitor_air.json``      passengers arriving by air, by month,
    Puerto Rico airport and origin airport (US Bureau of Transportation
    Statistics, T-100 segment data; the airline is summed away).
``site/data/visitor_lodging.json``  the Puerto Rico Tourism Company's room
    inventory (endorsed lodging: name, kind, municipio, rooms) and FPR's
    list of non-endorsed lodging (``visitor_lodging_non_endorsed.csv``:
    name and municipio; its room counts are not published).

What it reads, and what it never reads
--------------------------------------
Only the tables named in ``ALLOWED`` and, for each, only the columns named
there. Each is a result table of the model (3 to 163 rows): totals by year
and lodging type, not records. The model's inputs stay in Fabric: nightly
rates by hotel (Xotelo API), short-term rental figures (AirDNA), hotel
demand files (Discover Puerto Rico) and price observations are never
queried here, so they cannot reach this repository.

Sections held back
------------------
``HELD`` lists the sections the model team marks "not for external use".
They are left out of the file unless ``--include-held`` is given, and that
flag is for a local preview only. It is empty since 2026-12-02, when the
model team cleared the GDP and GNI results for publication.

How it signs in
---------------
1. A service principal, from the environment: ``FABRIC_TENANT_ID``,
   ``FABRIC_CLIENT_ID``, ``FABRIC_CLIENT_SECRET`` (the nightly refresh).
2. Or the Fabric CLI (``fab``), already signed in (a person's computer).
``FABRIC_WORKSPACE_ID`` and ``FABRIC_DATASET_ID`` name the workspace and the
semantic model "VEP Final Output Model"; they are not kept in this file.
``FABRIC_DATASET_AIR_ID`` ("Passenger Data - BTS") is optional: without it,
the air file is left as it is. The room inventory is read from "VEP Final
Output Model" too, so the refresh needs no access to "Hotel Pricing Model",
which also holds the hotel rate tables.

If Fabric cannot be reached (no sign-in, capacity paused), the script keeps
the file it already has and exits 0, so a refresh never blanks the page.

Until the model's semantic model carries ``ve_regions_yoy``, the regional
file is built from the rows the notebook's calculation gives when it is run
outside Fabric: ``--regions-rows PATH`` (a JSON list of the table's rows).

Usage: ``python visitor_economy.py [--include-held] [--out PATH] [--regions-rows PATH]``
"""
import argparse
import csv
import datetime
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.parse
import urllib.request

import muni_names

ROOT = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(ROOT, 'site', 'data', 'visitor_economy.json')
OUT_AIR = os.path.join(ROOT, 'site', 'data', 'visitor_air.json')
OUT_LODGING = os.path.join(ROOT, 'site', 'data', 'visitor_lodging.json')
OUT_REGIONS = os.path.join(ROOT, 'site', 'data', 'visitor_regions.json')
NON_ENDORSED = os.path.join(ROOT, 'visitor_lodging_non_endorsed.csv')
API = 'https://api.powerbi.com/v1.0/myorg'

# table -> columns read. Nothing outside this list is ever queried.
ALLOWED = {
    'lodging_model_yoy': ['model_year', 'data_type', 'category_code',
                          'metric', 'value'],
    've_region_yoy': ['region', 'model_year', 'data_type', 'category_code',
                      'metric', 'value'],
    # every tourism region, split from the island model (notebook 16_ve_regions)
    've_regions_yoy': ['region_id', 'region', 'model_year', 'data_type',
                       'category_code', 'metric', 'value'],
    'visitor_arrivals_spend_trend': ['year', 'overnight_visitors',
                                     'visitor_spend', 'data_type'],
    'growth_option_spend': ['rate', 'sort_order'],
    'growth_option_visitors': ['rate', 'sort_order'],
    'job_impact_summary_txt': ['line_order', 'line_item', 'value_prev',
                               'value_last'],
    'job_impact_table': ['category_order', 'job_category',
                         'bls_occupation_group', 'labor_share_txt',
                         'annual_wage_with_benefits_txt', 'spend_prev_txt',
                         'spend_last_txt', 'jobs_prev_txt', 'jobs_last_txt'],
    'job_impact_multipliers_txt': ['sort_order', 'multiplier_type',
                                   'scenario', 'multiplier_txt',
                                   'total_jobs_txt'],
    # the report's table "Census Data Used": the 2022 Economic Census figures
    # of each industry (two column names are left from the earlier method:
    # hourly_mean_txt holds the labor share, annual_mean_txt sales per worker)
    'job_bls_wages_txt': ['sort_order', 'occupation_group', 'occ_code',
                          'hourly_mean_txt', 'annual_mean_txt',
                          'employment_txt', 'bls_year_txt', 'use'],
    'gdp_gni_summary_txt': ['line_order', 'line_item', 'value_prev',
                            'value_last', 'prev_txt', 'last_txt',
                            'change_txt'],
    'gdp_gni_table': ['sort_order', 'lodging_type', 'direct_spend_txt',
                      'gdp_range_txt', 'gni_range_txt', 'old_gdp_txt',
                      'retention_txt', 'retention_basis'],
    # daily spending by category: the year columns are named daily_<year>,
    # so the whole (11-row) table is read and only those columns are kept
    'spend_output_composition': None,
}
# Two public sources, each read with one fixed query from the semantic model
# that the environment variable names. Both hold public data. name -> (environment variable with the
# model's id, DAX query)
QUERIES = {
    # BTS T-100 segments that land in Puerto Rico, summed over airlines
    'air_arrivals': ('FABRIC_DATASET_AIR_ID', """EVALUATE SUMMARIZECOLUMNS(
 t_t100d_segment_silver[YM], t_t100d_segment_silver[DEST],
 t_t100d_segment_silver[ORIGIN], t_t100d_segment_silver[ORIGIN_STATE_ABR],
 FILTER(ALL(t_t100d_segment_silver[DEST_STATE_ABR]),
        t_t100d_segment_silver[DEST_STATE_ABR] = "PR"),
 FILTER(ALL(t_t100d_segment_silver[YEAR]),
        t_t100d_segment_silver[YEAR] >= 2014),
 "pax", SUM(t_t100d_segment_silver[PASSENGERS]),
 "seats", SUM(t_t100d_segment_silver[SEATS]))"""),
    # the Tourism Company's room inventory, as the model keeps it; exposed in
    # "VEP Final Output Model", so the refresh never needs "Hotel Pricing Model"
    'endorsed_lodging': ('FABRIC_DATASET_ID', """EVALUATE SELECTCOLUMNS(
 gold_prtc_hotels, "name", gold_prtc_hotels[hotel_name],
 "kind", gold_prtc_hotels[category],
 "municipality", gold_prtc_hotels[municipality],
 "region", gold_prtc_hotels[region],
 "rooms", gold_prtc_hotels[endorsed_rooms],
 "snapshot", gold_prtc_hotels[snapshot_month])"""),
}
AIRPORTS = ['SJU', 'BQN', 'PSE', 'VQS', 'CPX', 'SIG', 'JRV', 'MAZ']
AIR_FLOOR = 0.005   # an origin under 0.5% of an airport's arrivals is "OTHER"
# sections the model team marks "not for external use" -> their tables
HELD = {}   # was {'gdp_gni': ['gdp_gni_summary_txt', 'gdp_gni_table']} until the model team cleared it (2026-12-02)

CATEGORIES = ['HOTEL_END', 'HOTEL_NEND', 'STR', 'VFR', 'CRUISE', 'DAY',
              'TOTAL']
METRICS = ['lodging_demand_nights', 'unique_visitors',
           'total_unique_visitor_nights', 'adr', 'addon_fee_pct',
           'adr_adjusted', 'lodging_daily_spend', 'non_lodging_daily_spend',
           'total_daily_spend', 'visitor_spend_total']
MONEY2 = {'adr', 'adr_adjusted', 'lodging_daily_spend',
          'non_lodging_daily_spend', 'total_daily_spend'}
# the regional table: figures kept, the ones that must add up to the island,
# and a plain word for each region (the page writes it before the region's name)
REGION_METRICS = ['lodging_demand_nights', 'unique_visitors',
                  'total_unique_visitor_nights', 'lodging_daily_spend',
                  'non_lodging_daily_spend', 'total_daily_spend',
                  'visitor_spend_total']
REGION_ADDS = ['unique_visitors', 'total_unique_visitor_nights',
               'visitor_spend_total']
REGION_PLAIN = {'reg-capital': 'Metro', 'reg-mar': 'East',
                'reg-atlantico': 'North', 'reg-caribe': 'South',
                'reg-cordillera': 'Central', 'reg-sol-norte': 'West, north',
                'reg-sol-sur': 'West, south'}
REGION_TYPES = ['HOTEL_END', 'HOTEL_NEND', 'STR', 'VFR']
JOB_KEYS = {
    'Visitor spend (model)': 'spend',
    'Jobs from visitor spending': 'visitor',
    'Jobs from local spending': 'local',
    'Total job impact (estimate)': 'total',
    'Visitor-spending jobs per $1B of spend': 'per_billion',
}
GDP_KEYS = {
    'Total economic impact': 'output',
    'Contribution to GDP': 'gdp',
    'Share of Puerto Rico GDP': 'gdp_share',
    'Puerto Rico GDP, 2025 (latest published, FRED)': 'pr_gdp',
    'Puerto Rico GNI, 2025 (latest published, FRED)': 'pr_gni',
}


class Unreachable(Exception):
    """Fabric could not be read; the caller keeps the file it has."""


# ---------- sign-in and query ----------

def _token():
    tenant = os.environ.get('FABRIC_TENANT_ID')
    client = os.environ.get('FABRIC_CLIENT_ID')
    secret = os.environ.get('FABRIC_CLIENT_SECRET')
    if not (tenant and client and secret):
        return None
    body = urllib.parse.urlencode({
        'grant_type': 'client_credentials', 'client_id': client,
        'client_secret': secret,
        'scope': 'https://analysis.windows.net/powerbi/api/.default',
    }).encode()
    url = 'https://login.microsoftonline.com/%s/oauth2/v2.0/token' % tenant
    try:
        with urllib.request.urlopen(urllib.request.Request(url, body),
                                    timeout=60) as r:
            return json.load(r)['access_token']
    except (urllib.error.URLError, KeyError, ValueError) as e:
        raise Unreachable('sign-in failed: %s' % e)


def _why(e):
    """An HTTP error with Fabric's own error code (for example
    PowerBIEntityNotFound), and nothing else of the answer: run logs are
    public."""
    try:
        code = json.loads(e.read())['error']['code']
        return '%s (%s)' % (e, re.sub(r'[^A-Za-z_]', '', code)[:60])
    except (AttributeError, KeyError, TypeError, ValueError, OSError):
        return str(e)


def _rows(payload):
    rows = payload['results'][0]['tables'][0].get('rows', [])
    return [{k.split('[')[-1].rstrip(']'): v for k, v in r.items()}
            for r in rows]


def make_reader():
    """Return read(table) -> list of dicts, limited to ALLOWED."""
    ws = os.environ.get('FABRIC_WORKSPACE_ID')
    ds = os.environ.get('FABRIC_DATASET_ID')
    if not (ws and ds):
        raise Unreachable('FABRIC_WORKSPACE_ID and FABRIC_DATASET_ID are '
                          'not set')
    token = _token()
    fab = shutil.which('fab')
    if not token and not fab:
        raise Unreachable('no service principal in the environment and no '
                          'Fabric CLI')

    # The service principal has access to the semantic models only, not to
    # the workspace, and the address with groups/<workspace> asks for both.
    where = ('datasets/%s/executeQueries' if token else
             'groups/' + ws + '/datasets/%s/executeQueries')

    def read(table):
        path = where % ds
        if table in QUERIES:
            other = os.environ.get(QUERIES[table][0])
            if not other:
                raise Unreachable('%s is not set' % QUERIES[table][0])
            path = where % other
            dax = QUERIES[table][1]
        elif table not in ALLOWED:
            raise ValueError('table not in the allowed list: %s' % table)
        elif ALLOWED[table] is None:
            dax = "EVALUATE '%s'" % table
        else:
            cols = ', '.join('"%s", \'%s\'[%s]' % (c, table, c)
                             for c in ALLOWED[table])
            dax = "EVALUATE SELECTCOLUMNS('%s', %s)" % (table, cols)
        body = json.dumps({
            'queries': [{'query': dax}],
            'serializerSettings': {'includeNulls': True}})
        if token:
            req = urllib.request.Request(
                API + '/' + path, body.encode(),
                {'Authorization': 'Bearer ' + token,
                 'Content-Type': 'application/json'})
            try:
                with urllib.request.urlopen(req, timeout=120) as r:
                    return _rows(json.load(r))
            except (urllib.error.URLError, KeyError, ValueError) as e:
                raise Unreachable('%s: %s' % (table, _why(e)))
        with tempfile.NamedTemporaryFile('w', suffix='.json', delete=False,
                                         encoding='utf-8') as f:
            f.write(body)
        try:
            p = subprocess.run(
                [fab, 'api', '-A', 'powerbi', '-X', 'post', path, '-i',
                 f.name], capture_output=True, text=True, encoding='utf-8')
        finally:
            os.unlink(f.name)
        try:
            d = json.loads(p.stdout)
            if d.get('status_code') != 200:
                raise ValueError(json.dumps(d.get('text'))[:300])
            return _rows(d['text'])
        except (ValueError, KeyError, TypeError) as e:
            raise Unreachable('%s: %s' % (table, e))

    return read


def tell(msg, level='warning'):
    """Print why Fabric was not read; on GitHub Actions also as an annotation
    and in the run summary, so a refresh that kept the old files says so."""
    print('visitor_economy: ' + msg)
    if not os.environ.get('GITHUB_ACTIONS'):
        return
    if 'sign-in failed' not in msg and re.search(r'HTTP Error 40[134]', msg):
        msg += (' (Fabric refused the identity: is it a member of its security '
                'group, does the group have Read and Build on the semantic '
                'model, and are the tenant settings for service principals '
                'and the Execute Queries REST API on? '
                'docs/visitor-economy.md)')
    print('::%s title=Visitor economy::%s' % (level, msg))
    summary = os.environ.get('GITHUB_STEP_SUMMARY')
    if summary:
        with open(summary, 'a', encoding='utf-8') as f:
            f.write('Visitor economy: %s\n\n' % msg)


# ---------- shaping ----------

def num(txt):
    """'$1,966M' -> 1966000000, '14,793' -> 14793, '22.0%' -> 0.22,
    '1.40x' -> 1.4, '' -> None."""
    if txt is None:
        return None
    s = str(txt).strip().replace(',', '').replace('$', '')
    if not s:
        return None
    mult = 1.0
    if s.endswith('%'):
        s, mult = s[:-1], 0.01
    elif s.endswith('x'):
        s = s[:-1]
    elif s.endswith('B'):
        s, mult = s[:-1], 1e9
    elif s.endswith('M'):
        s, mult = s[:-1], 1e6
    v = float(s) * mult
    return round(v, 4) if abs(v) < 1000 else int(round(v))


def rng(txt):
    """'$1,246M - $2,029M' -> [1246000000, 2029000000]; one value -> twice."""
    parts = [p for p in re.split(r'\s+-\s+', str(txt or '').strip()) if p]
    vals = [num(p) for p in parts]
    return [vals[0], vals[-1]] if vals else None


def _val(metric, v):
    if v is None:
        return None
    if metric == 'addon_fee_pct':
        return round(v, 4)
    if metric in MONEY2:
        return round(v, 2)
    return int(round(v))


def cube(rows):
    """Rows of (year, category, metric, value) -> {years, kind, values}.

    A zero that stands for "not modelled" (a category with no lodging
    nights, for example cruise passengers) is kept out, so a page never
    shows 0 for a figure the model does not make. Rows of the same cell are
    added, as the report does."""
    years = sorted({int(r['model_year']) for r in rows})
    kind = {}
    values = {}
    for r in rows:
        y, c, m = str(int(r['model_year'])), r['category_code'], r['metric']
        if c not in CATEGORIES or m not in METRICS:
            continue
        kind[y] = r['data_type']
        if not r['value']:
            continue
        cell = values.setdefault(y, {}).setdefault(m, {})
        # the report adds the rows of a cell (its measure is a SUM), and the
        # model can hold two rows for one: a zero and the value
        cell[c] = _val(m, cell.get(c, 0) + r['value'])
    cats = [c for c in CATEGORIES
            if any(c in mv for yv in values.values() for mv in yv.values())]
    return {'years': years, 'kind': kind, 'categories': cats,
            'values': values}


def build(read, include_held=False):
    held = [] if include_held else sorted(HELD)
    out = {
        'source': 'Foundation for Puerto Rico, Visitor Economy Performance '
                  '(VEP) model',
        'read': datetime.date.today().isoformat(),
        'held': held,
    }
    out['annual'] = cube(read('lodging_model_yoy'))
    reg = read('ve_region_yoy')
    out['region'] = dict(cube(reg), name=sorted({r['region'] for r in reg}))
    trend = sorted(read('visitor_arrivals_spend_trend'),
                   key=lambda r: r['year'])
    out['trend'] = {
        'actual': [[int(r['year']), int(round(r['overnight_visitors'])),
                    int(round(r['visitor_spend']))]
                   for r in trend if r['data_type'] == 'Actual'],
        'base': next(([int(r['year']), int(round(r['overnight_visitors'])),
                       int(round(r['visitor_spend']))]
                      for r in trend if r['data_type'] == 'Projection'), None),
        'to': max(int(r['year']) for r in trend),
        'growth_visitors': [r['rate'] for r in sorted(
            read('growth_option_visitors'), key=lambda r: r['sort_order'])],
        'growth_spend': [r['rate'] for r in sorted(
            read('growth_option_spend'), key=lambda r: r['sort_order'])],
    }
    summ = {}
    for r in read('job_impact_summary_txt'):
        k = JOB_KEYS.get(r['line_item'])
        if k:
            summ[k] = [int(round(r['value_prev'])), int(round(r['value_last']))]
    cats = []
    for r in sorted(read('job_impact_table'),
                    key=lambda r: r['category_order']):
        if not r['bls_occupation_group']:
            continue                      # the total row; summ carries it
        cats.append({
            'name': r['job_category'],
            'industries': r['bls_occupation_group'],
            'labor_share': num(r['labor_share_txt']),
            'sales_per_worker': num(r['annual_wage_with_benefits_txt']),
            'spend': [num(r['spend_prev_txt']), num(r['spend_last_txt'])],
            'jobs': [num(r['jobs_prev_txt']), num(r['jobs_last_txt'])],
        })
    out['jobs'] = {
        'summary': summ,
        'categories': cats,
        'multipliers': [
            {'type': r['multiplier_type'], 'case': r['scenario'],
             'x': num(r['multiplier_txt']), 'jobs': num(r['total_jobs_txt'])}
            for r in sorted(read('job_impact_multipliers_txt'),
                            key=lambda r: r['sort_order'])],
        'census': [census_row(r) for r in sorted(
            read('job_bls_wages_txt'), key=lambda r: r['sort_order'])],
    }
    out['spend'] = spend_by_category(read('spend_output_composition'))
    if 'gdp_gni' not in held:
        g, lines = {}, []
        for r in sorted(read('gdp_gni_summary_txt'),
                        key=lambda r: r['line_order']):
            lines.append(gdp_line(r))
            k = GDP_KEYS.get(r['line_item'])
            if k:
                g[k] = [r['value_prev'], r['value_last']]
            elif r['line_item'].startswith('Contribution to GNI'):
                g['gni'] = [rng(r['prev_txt']), rng(r['last_txt'])]
            elif r['line_item'] == 'Share of Puerto Rico GNI':
                g['gni_share'] = [rng(r['prev_txt']), rng(r['last_txt'])]
        out['gdp_gni'] = {
            'summary': g,
            'lines': lines,
            'by_type': [
                {'name': r['lodging_type'],
                 'spend': num(r['direct_spend_txt']),
                 'gdp': num(r['gdp_range_txt']),
                 'gni': rng(r['gni_range_txt']),
                 'output': num(r['old_gdp_txt']),
                 'retention': rng(r.get('retention_txt')),
                 'basis': r.get('retention_basis') or ''}
                for r in sorted(read('gdp_gni_table'),
                                key=lambda r: r['sort_order'])],
        }
    return out


def census_row(r):
    """One industry of the report's table "Census Data Used". Its last column
    reads "$1,206M of spend, 18,907 jobs": the model's spending and jobs."""
    use = re.match(r'\s*(\$[\d,.]+[MB]?) of spend, ([\d,]+) jobs', r.get('use') or '')
    return {'name': r['occupation_group'], 'code': str(r['occ_code']),
            'labor_share': num(r['hourly_mean_txt']),
            'sales_per_worker': num(r['annual_mean_txt']),
            'employees': num(r['employment_txt']),
            'year': int(num(r['bls_year_txt'])),
            'spend': num(use.group(1)) if use else None,
            'jobs': num(use.group(2)) if use else None}


def gdp_line(r):
    """One line of the report's table "Summary and Puerto Rico GDP and GNI":
    its words, the two years (a value, or [low, high] for a range; shares as
    fractions) and the model's note."""
    def val(txt):
        v = rng(txt)
        return None if v is None else v[0] if v[0] == v[1] else v
    return {'item': r['line_item'], 'prev': val(r.get('prev_txt')),
            'last': val(r.get('last_txt')),
            'share': '%' in str(r.get('last_txt') or ''),
            'note': r.get('change_txt') or ''}


def spend_by_category(rows):
    """What one visitor spends in a day, by category, for the years the
    model gives: {years, categories: [{name, daily: [..]}], total: [..]}."""
    years = sorted({int(m.group(1)) for r in rows for k in r
                    for m in [re.match(r'daily_(\d{4})$', k)] if m})
    cats, total = [], None
    for r in sorted(rows, key=lambda r: r['category_order']):
        daily = [None if r.get('daily_%d' % y) is None
                 else round(r['daily_%d' % y], 2) for y in years]
        if r['category'].lower().startswith('total'):
            total = daily
        else:
            cats.append({'name': r['category'], 'daily': daily})
    return {'years': years, 'categories': cats, 'total': total}


def build_air(read):
    """Passengers landing at each Puerto Rico airport by month and origin
    airport. An origin with under AIR_FLOOR of an airport's passengers is
    added into "OTHER"; origins inside Puerto Rico are added into "PR"
    (flights within the island, not arrivals to it)."""
    rows = [r for r in read('air_arrivals')
            if r['DEST'] in AIRPORTS and r['pax']]
    months = sorted({r['YM'][:7] for r in rows})
    mi = {m: i for i, m in enumerate(months)}
    tot, dest_tot, state = {}, {}, {}
    for r in rows:
        k = (r['DEST'], r['ORIGIN'])
        tot[k] = tot.get(k, 0) + r['pax']
        dest_tot[r['DEST']] = dest_tot.get(r['DEST'], 0) + r['pax']
        state[r['ORIGIN']] = r['ORIGIN_STATE_ABR']
    series, seats = {}, {}
    for r in rows:
        d, o, m = r['DEST'], r['ORIGIN'], mi[r['YM'][:7]]
        s = seats.setdefault(d, [0] * len(months))
        s[m] += int(r['seats'] or 0)
        if state[o] == 'PR':
            key = 'PR'
        elif tot[(d, o)] < AIR_FLOOR * dest_tot[d]:
            key = 'OTHER'
        else:
            key = o
        cell = series.setdefault(d, {}).setdefault(key, {})
        cell[m] = cell.get(m, 0) + int(r['pax'])
    return {
        'source': 'US Bureau of Transportation Statistics, T-100 segment '
                  'data, as kept in FPR\'s Visitor Economy Performance model',
        'read': datetime.date.today().isoformat(),
        'months': months,
        'airports': [a for a in AIRPORTS if a in series],
        'state': {o: state[o] for d in sorted(series) for o in sorted(series[d])
                  if state.get(o)},
        'arrivals': {d: {o: [list(x) for x in sorted(c.items())]
                         for o, c in sorted(series[d].items())}
                     for d in AIRPORTS if d in series},
        'seats': {d: seats[d] for d in AIRPORTS if d in seats},
    }


def check_air(out):
    if len(out['months']) < 24 or 'SJU' not in out['arrivals']:
        raise ValueError('air arrivals are too short')
    last = len(out['months']) - 1
    sju = sum(v for c in out['arrivals']['SJU'].values()
              for m, v in c if m == last)
    if sju < 100000:
        raise ValueError('San Juan has too few passengers in %s: %s'
                         % (out['months'][-1], sju))


def read_non_endorsed(path=NON_ENDORSED):
    with open(path, encoding='utf-8', newline='') as f:
        return [{'n': r['name'].strip(), 'm': r['municipality'].strip()}
                for r in csv.DictReader(f)]


def build_lodging(read, muni):
    """The endorsed inventory and the non-endorsed list. muni(name) gives
    the municipio's geoid and its name as the observatory writes it."""
    rows = read('endorsed_lodging')
    endorsed = sorted(({'n': r['name'].strip(), 'k': r['kind'],
                        'g': muni(r['municipality'])[0],
                        'm': muni(r['municipality'])[1],
                        'rooms': int(r['rooms'] or 0)} for r in rows),
                      key=lambda r: (r['m'], r['n']))
    snap = max(str(r['snapshot']) for r in rows)
    non = []
    for r in read_non_endorsed():
        try:
            g, m = muni(r['m'])
        except ValueError:      # the list gives no municipio for it
            g, m = None, ''
        non.append({'n': r['n'], 'g': g, 'm': m})
    non.sort(key=lambda r: (r['m'] or '~', r['n']))
    return {
        'source': 'Puerto Rico Tourism Company, room inventory (endorsed '
                  'lodging); Foundation for Puerto Rico (non-endorsed list)',
        'read': datetime.date.today().isoformat(),
        'snapshot': '%s-%s' % (snap[:4], snap[4:6]),
        'endorsed': endorsed,
        'non_endorsed': non,
    }


def build_regions(rows, places):
    """The regional table -> one cube per region.

    rows: rows of ve_regions_yoy. places: region_places(), the observatory's
    name, municipios and outline of each region.
    values[region][year][metric][category]; share[region][lodging type] is
    the region's part of the island for that lodging type (the allocation)."""
    cats = [c for c in CATEGORIES if c != 'DAY']
    ids = [g for g in REGION_PLAIN if any(r['region_id'] == g for r in rows)]
    unknown = sorted({r['region_id'] for r in rows} - set(REGION_PLAIN))
    if unknown:
        raise ValueError('regions not known to the page: %s' % unknown)
    kind, values, share = {}, {g: {} for g in ids}, {g: {} for g in ids}
    for r in rows:
        if r['value'] is None or r['category_code'] not in cats:
            continue
        y, g, c, m = str(int(r['model_year'])), r['region_id'], r['category_code'], r['metric']
        kind[y] = r['data_type']
        if m == 'allocation_share' and c in REGION_TYPES:
            share[g][c] = round(r['value'], 4)
        if m not in REGION_METRICS:
            continue
        v = r['value']
        v = round(v, 2) if m in MONEY2 else int(round(v))
        values[g].setdefault(y, {}).setdefault(m, {})[c] = v
    return {
        'source': 'Foundation for Puerto Rico, Visitor Economy Performance '
                  '(VEP) model, estimate by tourism region',
        'read': datetime.date.today().isoformat(),
        'years': sorted(int(y) for y in kind),
        'kind': kind,
        'ids': ids,   # the observatory's region ids: the data contract joins on them
        'frame': places['frame'],
        'regions': [dict({'id': g, 'plain': REGION_PLAIN[g]}, **places['regions'][g])
                    for g in ids],
        'categories': [c for c in cats if any(
            c in mv for g in ids for yv in values[g].values()
            for mv in yv.values())],
        'values': values,
        'share': share,
    }


def check_regions(out, annual):
    """Refuse a regional file whose regions do not add up to the island."""
    if len(out['regions']) != len(REGION_PLAIN):
        raise ValueError('regions: %d of %d' % (len(out['regions']), len(REGION_PLAIN)))
    for y in out['years']:
        isl = annual['values'].get(str(y))
        if not isl:
            raise ValueError('regions: the island file has no year %s' % y)
        for m in REGION_ADDS:
            for c, want in isl.get(m, {}).items():
                if c == 'DAY':
                    continue
                got = sum(out['values'][r['id']].get(str(y), {}).get(m, {}).get(c, 0)
                          for r in out['regions'])
                # the file rounds each region to a whole number: seven
                # regions can be off by a few units, never by a share
                if abs(got - want) > max(10, 2e-6 * abs(want)):
                    raise ValueError('regions do not add up to the island: '
                                     '%s %s %s: %s vs %s' % (y, m, c, got, want))
    for g, s in out['share'].items():
        if sorted(s) != sorted(REGION_TYPES):
            raise ValueError('regions: %s lacks a share' % g)
    for c in REGION_TYPES:
        tot = sum(s[c] for s in out['share'].values())
        if abs(tot - 1) > 0.001:
            raise ValueError('regions: shares of %s add to %s' % (c, tot))


def region_places(width=900, grid=2):
    """The seven tourism regions as the observatory defines them
    (site/data/geo/regions.json), each with its name, its municipios and its
    outline for the page's map.

    The outline is the municipio outlines of the site (municipios.geojson)
    joined by region, on a flat drawing ``width`` units wide, east-west
    distances shortened by cos(18.2 degrees) as on the other maps of the
    Knowledge Area. Corners are whole numbers on a grid of 1/``grid`` unit,
    so two regions that share a border share its corners. ``d`` is an SVG
    path in grid units; ``at`` is a point inside the largest piece, for a
    label. Mona and Desecheo are not drawn. -> {'frame': [w, h], 'regions': {id: {name, municipios, d, at}}}"""
    import math

    import shapely
    from shapely.geometry import shape
    from shapely.ops import unary_union
    data = os.path.join(ROOT, 'site', 'data')
    doc = json.load(open(os.path.join(data, 'geo', 'regions.json'), encoding='utf-8'))
    geo = json.load(open(os.path.join(data, 'municipios.geojson'), encoding='utf-8'))
    shp = {f['properties']['GEOID']: shape(f['geometry']) for f in geo['features']}
    # Mona and Desecheo (Mayagüez; no residents) lie far to the west: left
    # out, the island fills the drawing
    shp = {i: unary_union([p for p in getattr(g, 'geoms', [g]) if p.centroid.x > -67.4])
           for i, g in shp.items()}
    x0, y0, x1, y1 = unary_union(list(shp.values())).bounds
    k = math.cos(math.radians(18.2))
    sc = width * grid / ((x1 - x0) * k)

    def flat(c):
        out = c.copy()
        out[:, 0] = (c[:, 0] - x0) * k * sc
        out[:, 1] = (y1 - c[:, 1]) * sc
        return out

    def path(ring):
        pts = [(int(round(x)), int(round(y))) for x, y in ring.coords][:-1]
        d, (px, py) = 'M%d %d' % pts[0] + 'l', pts[0]
        for x, y in pts[1:]:
            d += ('' if d[-1] == 'l' else ' ') + '%d %d' % (x - px, y - py)
            px, py = x, y
        return d.replace(' -', '-') + 'z'

    out = {}
    for r in doc['regions']:
        if r['kind'] != 'tourism':
            continue
        g = shapely.set_precision(unary_union(
            [shapely.set_precision(shapely.transform(shp[i], flat), 1) for i in r['ids']]), 1)
        polys = sorted(getattr(g, 'geoms', [g]), key=lambda p: -p.area)
        keep = [p for p in polys if p.area >= 6 * grid * grid]   # islets under 6 square units are not drawn
        big = keep[0]
        at = big.centroid if big.contains(big.centroid) else big.representative_point()
        out[r['id']] = {
            'name': r['name']['es'], 'municipios': r['names'],
            'd': ''.join(path(p.exterior) + ''.join(
                path(h) for h in p.interiors if shapely.Polygon(h).area >= 6 * grid * grid) for p in keep),
            'at': [int(round(at.x)), int(round(at.y))]}
    return {'frame': [width * grid, int(math.ceil((y1 - y0) * sc))], 'regions': out}


def check_lodging(out):
    if len(out['endorsed']) < 100 or len(out['non_endorsed']) < 50:
        raise ValueError('a lodging list is too short')
    if sum(r['rooms'] for r in out['endorsed']) < 10000:
        raise ValueError('too few endorsed rooms')
    if any('rooms' in r for r in out['non_endorsed']):
        raise ValueError('the non-endorsed list carries no room count')
    if sum(1 for r in out['non_endorsed'] if not r['g']) > 5:
        raise ValueError('too many non-endorsed lodgings without a municipio')


def municipio_namer():
    """name as a source writes it -> (geoid, the observatory's name)."""
    cw = json.load(open(muni_names.CROSSWALK, encoding='utf-8'))
    names = {}
    for u in cw['units']['municipio']:
        r = dict(zip(cw['fields'], u))
        names[r['id']] = r['name_es']

    def muni(name):
        g = muni_names.municipio_id(name)
        if g not in names:
            raise ValueError('unknown municipio: %r' % name)
        return g, names[g]
    return muni


def check_east(out):
    """Refuse an East study whose groups do not add to its totals, or job
    figures that were worked out from another run of the island's spending."""
    for y, v in out['region']['values'].items():
        for m in ('visitor_spend_total', 'unique_visitors',
                  'total_unique_visitor_nights'):
            if m not in v:
                continue
            # the model leaves the days of day visitors out of its nights
            out_of = ('TOTAL', 'DAY') if m.endswith('_nights') else ('TOTAL',)
            parts = sum(n or 0 for c, n in v[m].items() if c not in out_of)
            if abs(parts - v[m]['TOTAL']) > max(10, 2e-6 * v[m]['TOTAL']):
                raise ValueError('East study %s: the groups of %s do not add '
                                 'to the total: %s vs %s'
                                 % (y, m, parts, v[m]['TOTAL']))
    isl = out['annual']['values'][str(out['annual']['years'][-1])]
    got = out['jobs']['summary'].get('spend', [None])[-1]
    want = isl['visitor_spend_total']['TOTAL']
    if got is not None and abs(got - want) > max(10, 2e-6 * want):
        raise ValueError('the job figures rest on another run of the island '
                         'model: spending of %s vs %s' % (got, want))


def check(out):
    """Refuse a result that would put a broken page on the site."""
    a = out['annual']
    last = str(a['years'][-1])
    spend = a['values'][last]['visitor_spend_total']
    parts = sum(v for k, v in spend.items() if k != 'TOTAL')
    if abs(parts - spend['TOTAL']) > 0.005 * spend['TOTAL']:
        raise ValueError('lodging types do not add to the total: %s vs %s'
                         % (parts, spend['TOTAL']))
    if len(out['trend']['actual']) < 5 or not out['trend']['base']:
        raise ValueError('trend series is too short')
    if not out['jobs']['categories'] or 'total' not in out['jobs']['summary']:
        raise ValueError('job tables are empty')
    check_east(out)
    sp = out.get('spend')
    if sp:
        for k in range(len(sp['years'])):
            parts = sum(c['daily'][k] or 0 for c in sp['categories'])
            if abs(parts - sp['total'][k]) > 0.01 * sp['total'][k]:
                raise ValueError('spending categories do not add to the '
                                 'total: %s vs %s' % (parts, sp['total'][k]))
    if out['held'] and 'gdp_gni' in out:
        raise ValueError('a held section is in the output')


def write(path, obj):
    with open(path, 'w', encoding='utf-8', newline='\n') as f:
        json.dump(obj, f, ensure_ascii=False, separators=(',', ':'))
        f.write('\n')


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--include-held', action='store_true',
                    help='local preview only: also write the held sections')
    ap.add_argument('--out', default=OUT)
    ap.add_argument('--regions-rows', help='rows of ve_regions_yoy in a JSON '
                    'file: write only the regional file from them, and check '
                    'it against the island file already here')
    args = ap.parse_args(argv)
    if args.regions_rows:
        rows = json.load(open(args.regions_rows, encoding='utf-8'))
        reg = build_regions(rows, region_places())
        check_regions(reg, json.load(open(OUT, encoding='utf-8'))['annual'])
        write(OUT_REGIONS, reg)
        print('visitor_economy: wrote %s (%d bytes) from %s'
              % (os.path.basename(OUT_REGIONS), os.path.getsize(OUT_REGIONS),
                 args.regions_rows))
        return 0
    try:
        read = make_reader()
        out = build(read, args.include_held)
    except Unreachable as e:
        tell('Fabric not read (%s); keeping %s'
             % (e, os.path.basename(args.out)))
        return 0
    check(out)
    write(args.out, out)
    if args.out == OUT:           # the companion files, public build only
        for name, path, make, test in (
                ('regions', OUT_REGIONS,
                 lambda r: build_regions(r('ve_regions_yoy'), region_places()),
                 lambda x: check_regions(x, out['annual'])),
                ('air arrivals', OUT_AIR, build_air, check_air),
                ('lodging', OUT_LODGING,
                 lambda r: build_lodging(r, municipio_namer()),
                 check_lodging)):
            try:
                extra = make(read)
            except Unreachable as e:
                tell('%s not read (%s); keeping %s'
                     % (name, e, os.path.basename(path)),
                     'notice' if 'is not set' in str(e) else 'warning')
                continue
            test(extra)
            write(path, extra)
            print('visitor_economy: wrote %s (%d bytes)'
                  % (os.path.basename(path), os.path.getsize(path)))
        import tourism_supply   # the Tourism supply page counts the endorsed lodging: its file follows this one (docs/tourism-supply.md)
        tourism_supply.build()
    print('visitor_economy: wrote %s (%d bytes), years %s, held %s'
          % (args.out, os.path.getsize(args.out), out['annual']['years'],
             out['held'] or 'none'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
