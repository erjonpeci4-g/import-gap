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
    'xk_world':      ('eurostat', 2004, eurostat('A', 'XK', 'WORLD', '1+2', BOTH, False), eurostat_rows),
    'xk_partners':   ('eurostat', 2007, eurostat('A', 'XK', '', '1', BOTH, True), eurostat_rows),
    'xk_months':     ('eurostat', YEAR - 2, eurostat('M', 'XK', 'WORLD', '1+2', BOTH, True), eurostat_rows),
    'peers':         ('eurostat', 2004, eurostat('A', '+'.join(PEERS), 'WORLD', '1+2', 'VALUE_EUR', True), eurostat_rows),
    'mirror':        ('eurostat', 2010, eurostat('A', '', 'XK', '2', BOTH, True), eurostat_rows),
}


def parts(source):
    first = SOURCES[source][1]
    if first is None:
        return ['all']
    last = YEAR if source == 'xk_months' else YEAR - 1
    return [str(y) for y in range(first, last + 1)]
