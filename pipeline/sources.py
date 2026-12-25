"""Every official table we read: how to ask for it and how to turn the answer into plain rows.

A row is (reporter, partner, product, flow, measure, period, value). Flow 1 is import, 2 is export.
"""
import csv, io, json, re
from datetime import date
from urllib.parse import quote
from . import web

ASK = 'https://askdata.rks-gov.net/api/v1/{lang}/ASKdata/'
PEERS = {'AL': 2.4, 'MK': 1.8, 'ME': 0.62, 'BA': 3.4, 'MD': 2.4, 'GE': 3.7}  # million people, about 2024
YEAR = date.today().year


def pxweb(table, lang='en'):
    url = ASK.format(lang=lang) + quote(table)
    return url, web.call(url, {'query': [], 'response': {'format': 'json-stat2'}}).content


def cube(raw):
    """Turns a json-stat2 answer into (codes and labels per dimension, value)."""
    d = json.loads(raw)
    axes = []
    for i in d['id']:
        c = d['dimension'][i]['category']
        axes.append([(k, c['label'][k]) for k in sorted(c['index'], key=c['index'].get)])
    for n, v in enumerate(d['value']):
        if v is None:
            continue
        spot = []
        for ax in reversed(axes):
            n, k = divmod(n, len(ax))
            spot.append(ax[k])
        yield spot[::-1], v


def ask_products(flow):
    def rows(raw):
        return [('XK', 'WORLD', p[1][:4], flow, 'VALUE_EUR', y[1], round(v * 1000)) for (p, y), v in cube(raw)]
    return rows


def ask_chapters(flow):
    return lambda raw: [('XK', 'WORLD', p[1][:2], flow, 'VALUE_EUR', t[1].replace('M', '-'), round(v * 1000))
                        for (p, t), v in cube(raw) if p[1][:2].isdigit()]


def ask_countries(raw):
    return [('XK', c[1].split(':')[0].strip() or '??', 'TOTAL', '1', 'VALUE_EUR', t[1].replace('M', '-'), round(v * 1000))
            for (c, t), v in cube(raw)]


def ask_year_chapters(raw):
    out = []
    for spot, v in cube(raw):
        words = [s[1] for s in spot]
        year = next(w for w in words if w.isdigit() and len(w) == 4)
        chapter = next(w for w in words if w[:2].isdigit() and not (w.isdigit() and len(w) == 4))
        flow = next(w for w in words if w not in (year, chapter)).lower()
        if 'imp' in flow or 'exp' in flow:
            out.append(('XK', 'WORLD', chapter[:2], '1' if 'imp' in flow else '2', 'VALUE_EUR', year, round(v * 1000)))
    return out


def eurostat_rows(raw):
    return [(r['reporter'], r['partner'], r['product'], r['flow'], r['indicators'], r['TIME_PERIOD'], float(r['OBS_VALUE']))
            for r in csv.DictReader(io.StringIO(raw.decode('utf8'))) if r['OBS_VALUE']]


FARM = {  # the agency's crop names -> the 4-digit product they are sold as (our own matching)
    'Wheat': '1001', 'Corn': '1005', 'Potato': '0701', 'Beans for grain (dry)': '0713', 'Tomatoes': '0702', 'Cucumber': '0707',
    'Onions': '0703', 'Garlic': '0703', 'Leek': '0703', 'Cabbage': '0704', 'Cauliflower': '0704', 'Peppers': '0709', 'Spinach': '0709',
    'Corn squash': '0709', 'Parsley': '0709', 'Aubergine': '0709', 'Watermelon': '0807', 'Melon': '0807', 'Apples': '0808', 'Pear': '0808',
    'Quince': '0808', 'Plum': '0809', 'Cherry': '0809', 'Sour cherry': '0809', 'Peaches': '0809', 'Apricots': '0809', 'Nuts': '0802',
    'Hazelnut': '0802', 'Strawbeyy': '0810', 'Raspberry': '0810', 'Blackberry': '0810', 'Bilberry': '0810', 'Aronia': '0810'}


def several(folder, tables):
    """Some topics are split over small tables. They are kept together as one file, each table untouched inside it."""
    def get(part, codes):
        got = {t: json.loads(pxweb(f'{folder}/{t}.px')[1]) for t in tables}
        return ASK.format(lang='en') + quote(folder), json.dumps(got, ensure_ascii=False).encode('utf8')
    return get


def farm_rows(raw):
    tons = {}
    for table in json.loads(raw).values():
        for (year, crop, what), v in cube(json.dumps(table)):
            if crop[1] in FARM and what[1].startswith('Production'):
                key = FARM[crop[1]], year[1]
                tons[key] = tons.get(key, 0) + v
    return [('XK', 'HOME', p, 'grown', 'TONS', y, v) for (p, y), v in tons.items()]


def factory_rows(raw):
    """The year comes from the data: two of these tables say 2023 in their title and hold 2022."""
    out = {}
    for table in json.loads(raw).values():
        for (kind, year, unit, what), v in cube(json.dumps(table)):
            if what[1] == 'Quantity produced' and v > 0:
                key = kind[1][:4], unit[1], year[1]
                out[key] = out.get(key, 0) + v
    return [('XK', 'HOME', c, 'made', u, y, v) for (c, u, y), v in out.items()]


def industry_map(part, codes):
    url = 'https://ec.europa.eu/eurostat/api/dissemination/files/?file=' + quote('comext/COMEXT_METADATA/CLASSIFICATIONS_AND_RELATIONS/RELATIONS/CN8-CPA22.txt', safe='')
    return url, web.call(url).content


def map_rows(raw):
    """How many detailed codes of a 4-digit product belong to each kind of factory (4-digit industry class)."""
    out = {}
    for line in raw.decode('utf8').splitlines():
        cn, kind, _, until = line.split('\t')[:4]
        if until.endswith('2500') and cn.isdigit() and kind[:4].isdigit():
            out[cn[:4], kind[:4]] = out.get((cn[:4], kind[:4]), 0) + 1
    return [('EU', 'MAP', p, 'map', k, 'now', n) for (p, k), n in out.items()]


def product_names(part, codes):
    url = (f'{web.EUROSTAT}/statistics/1.0/data/DS-059341?format=JSON&freq=A&reporter=XK&partner=WORLD&flow=1'
           f'&indicators=VALUE_EUR&time={YEAR - 1}')
    return url, web.call(url).content


def name_rows(raw):
    names = json.loads(raw)['dimension']['product']['category']['label']
    return [('EU', 'NAMES', k, 'name', ' '.join(v.split()), 'now', 0) for k, v in names.items() if re.fullmatch(r'\d{4}(\d\d)?', k)]


not_at_eurostat = set()  # codes the agency uses that Eurostat does not know, learned from its own error message


def eurostat(freq, reporter, partner, flow, measures, four_digits):
    def get(part, codes):
        a, b = (f'{part}-01', f'{part}-12') if freq == 'M' else (part, part)
        while True:
            products = '+'.join(c for c in codes if c not in not_at_eurostat) if four_digits else ''
            try:
                return web.eurostat_csv(f'{freq}.{reporter}.{partner}.{products}.{flow}.{measures}', a, b)
            except web.SourceDown as e:
                odd = set(re.findall(r'\b\d{4}\b', str(e).split('PRODUCT=')[1])) if 'PRODUCT=' in str(e) else set()
                if not odd - not_at_eurostat:
                    raise
                not_at_eurostat.update(odd)
    return get


BOTH = 'VALUE_EUR+QUANTITY_KG'
T = 'External trade/'
# name: (site, first year or None for one file, how to fetch, how to read)
SOURCES = {
    'ask_import':    ('ask', None, lambda p, c: pxweb(T + 'Yearly indicators/tab07.px'), ask_products('1')),
    'ask_export':    ('ask', None, lambda p, c: pxweb(T + 'Yearly indicators/tab06.px'), ask_products('2')),
    'ask_chapters':  ('ask', None, lambda p, c: pxweb(T + 'Yearly indicators/tab03.px'), ask_year_chapters),
    'ask_month_in':  ('ask', None, lambda p, c: pxweb(T + 'Monthly indicators/04_imp_kap.px'), ask_chapters('1')),
    'ask_month_out': ('ask', None, lambda p, c: pxweb(T + 'Monthly indicators/03_exp_kap.px'), ask_chapters('2')),
    'ask_countries': ('ask', None, lambda p, c: pxweb(T + 'Monthly indicators/07_imp_country.px'), ask_countries),
    'farms':         ('ask', None, several('Agriculture/Agricultural Household Survey', ['aeb02', 'aeb03Perimet', 'aeb05Pemet']), farm_rows),
    'factories':     ('ask', None, several('PRODCOM', [f'Newprodcom{n}' for n in range(1, 9)]), factory_rows),
    'xk_world':      ('eurostat', 2004, eurostat('A', 'XK', 'WORLD', '1+2', BOTH, False), eurostat_rows),
    'xk_partners':   ('eurostat', 2007, eurostat('A', 'XK', '', '1', BOTH, True), eurostat_rows),
    'xk_months':     ('eurostat', YEAR - 2, eurostat('M', 'XK', 'WORLD', '1+2', BOTH, True), eurostat_rows),
    'peers':         ('eurostat', 2004, eurostat('A', '+'.join(PEERS), 'WORLD', '1+2', 'VALUE_EUR', True), eurostat_rows),
    'industry_map':  ('eurostat', None, industry_map, map_rows),
    'product_names': ('eurostat', None, product_names, name_rows),
    'mirror':        ('eurostat', 2010, eurostat('A', '', 'XK', '2', BOTH, True), eurostat_rows),
}


def parts(source):
    first = SOURCES[source][1]
    if first is None:
        return ['all']
    last = YEAR if source == 'xk_months' else YEAR - 1
    return [str(y) for y in range(first, last + 1)]
