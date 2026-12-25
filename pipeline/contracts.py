"""Checks a download against its contract before it is accepted. A broken one is set aside; the last good one stays."""
from collections import Counter
from pathlib import Path
import yaml

HERE = Path(__file__).resolve().parent.parent / 'contracts'
COLUMNS = ('reporter', 'partner', 'product', 'flow', 'measure', 'period', 'value')


def load(source):
    return yaml.safe_load((HERE / f'{source}.yml').read_text('utf8'))


def broken(rules, rows, before=None):
    """The list of broken promises, empty when the download is fine. `rows` follow COLUMNS."""
    out = []
    if len(rows) < rules['min_rows']:
        out.append(f'{len(rows)} rows, at least {rules["min_rows"]} promised')
    if before and len(rows) < before * (1 - rules.get('max_drop', 0.2)):
        out.append(f'{len(rows)} rows, the last good copy had {before}')
    again = [k for k, n in Counter(r[:6] for r in rows).items() if n > 1]
    if again:
        out.append(f'{len(again)} rows appear twice, for example {again[0]}')
    low = [r for r in rows if r[6] < 0]
    if low:
        out.append(f'{len(low)} negative amounts, for example {low[0]}')
    for i, name in enumerate(COLUMNS[:6]):
        allowed = rules.get('allowed', {}).get(name)
        if allowed:
            odd = {r[i] for r in rows} - set(map(str, allowed))
            if odd:
                out.append(f'unknown {name}: {sorted(odd)[:5]}')
    if rules.get('product_pattern'):
        import re
        odd = [r[2] for r in rows if not re.fullmatch(rules['product_pattern'], r[2])]
        if odd:
            out.append(f'{len(odd)} strange product codes, for example {odd[0]!r}')
    for code in rules.get('must_have', []):
        if not any(r[2] == code for r in rows):
            out.append(f'product {code} is missing')
    return out
