"""Step 4: the "could be made here" score, from eight plain signals, and its test on past years.

python -m pipeline.rank          score today's products with the frozen points
python -m pipeline.rank --learn  choose the points on 2009-2013 (writes score.json)
python -m pipeline.rank --test   the one-off test: rank with data up to 2019, look at 2023-2025
"""
import json, sys
from collections import defaultdict
from pathlib import Path
import numpy as np
from . import db
from .sources import PEERS

HERE = Path(__file__).resolve().parent.parent
POINTS = HERE / 'score.json'
NEAR = ('AL', 'MK', 'XS', 'ME', 'BA')
SIGNALS = ('size', 'steady', 'growth', 'cheap_per_kilo', 'exports', 'related', 'similar_countries', 'near')
DEV, TEST, TOP = (2009, 2010, 2011, 2012, 2013), 2019, 50


def facts():
    with db.connect() as con:
        q = lambda s: con.execute(s).fetchall()
        f = {'year': {(p, y): (float(i), float(k), float(e)) for p, y, i, k, e in q('select product, year, import_eur, import_kg, export_eur from gap.product_year')},
             'peer': {(p, r, y): (float(e), float(i)) for p, r, y, e, i in q('select product, reporter, year, export_eur, import_eur from gap.peer_year')},
             'out': dict(q("select product, ruled_out from gap.products where ruled_out is not null and ruled_out <> ''"))}
        near = defaultdict(float)
        for p, y, e in q(f"select product, year, sum(eur) from gap.product_seller where partner in {NEAR} group by 1, 2"):
            near[p, y] = float(e)
    f['near'] = near
    f['products'] = sorted({p for p, _ in f['year']} - {'9999', '9900'})
    return f


def signals(f, T, least=1e6):
    """The eight signals for every product in play, using nothing later than year T."""
    zero = (0.0, 0.0, 0.0)
    now, before, five = range(T - 2, T + 1), range(T - 5, T - 2), range(T - 4, T + 1)
    mean = lambda p, years, i: sum(f['year'].get((p, y), zero)[i] for y in years) / len(years)
    chapter = defaultdict(float)
    for p in f['products']:
        chapter[p[:2]] += mean(p, now, 2)
    out = {}
    for p in f['products']:
        size = mean(p, now, 0)
        if size < least or p in f['out']:
            continue
        kilos, old, usual = mean(p, now, 1), mean(p, before, 0), mean(p, five, 0)
        exports = mean(p, now, 2)
        makers = []
        for c, people in PEERS.items():
            years = [f['peer'][p, c, y] for y in now if (p, c, y) in f['peer']]
            if years and sum(e for e, _ in years) / 3 >= people * 1e6 and sum(e for e, _ in years) >= sum(i for _, i in years) / 2:
                makers.append(c)
        out[p] = dict(size=size, steady=min(f['year'].get((p, y), zero)[0] for y in five) / usual if usual else 0,
                      growth=(size / old) ** (1 / 3) - 1 if old > 1e5 else 0, cheap_per_kilo=-size / kilos if kilos else -1e9,
                      exports=exports, related=chapter[p[:2]] - exports, similar_countries=len(makers), makers=makers,
                      near=sum(f['near'][p, y] for y in now) / 3 / size)
    return out


def places(sig):
    """Each signal as a place from 0 (lowest) to 1 (highest) among the products in play. Equal values share a place."""
    names = list(sig)
    X = np.zeros((len(names), len(SIGNALS)))
    for j, s in enumerate(SIGNALS):
        v = np.array([sig[p][s] for p in names], float)
        order = np.sort(v)
        X[:, j] = (np.searchsorted(order, v, 'left') + np.searchsorted(order, v, 'right') - 1) / 2 / max(len(v) - 1, 1)
    return names, X


def came_true(f, p, T):
    """None when the product left the product list, else whether exports really rose."""
    zero, now, later = (0.0, 0.0, 0.0), range(T - 2, T + 1), range(T + 4, T + 7)
    if not sum(f['year'].get((p, y), zero)[0] for y in later):
        return None
    a = sum(f['year'].get((p, y), zero)[2] for y in now) / 3
    b = sum(f['year'].get((p, y), zero)[2] for y in later) / 3
    return b >= 2 * a and b - a >= 250_000


def sample(f, T):
    sig = signals(f, T)
    hit = {p: came_true(f, p, T) for p in sig}
    sig = {p: s for p, s in sig.items() if hit[p] is not None}
    names, X = places(sig)
    return names, X, np.array([hit[p] for p in names], float), sig


def learn(X, y, pull=3.0, steps=4000):
    """Logistic regression where no signal may count against a product, so every point can be explained."""
    w, b, n = np.zeros(X.shape[1]), 0.0, len(y)
    M = X - X.mean(0)
    for _ in range(steps):
        miss = 1 / (1 + np.exp(-(M @ w + b))) - y
        w = np.maximum(0, w - 1.0 * (M.T @ miss + pull * w) / n)
        b -= 1.0 * miss.mean()
    return w


def quality(score, y):
    order = np.argsort(-score, kind='stable')
    got = y[order]
    precision = np.cumsum(got) / np.arange(1, len(got) + 1)
    return int(got[:TOP].sum()), float((precision * got).sum() / max(got.sum(), 1))


def as_points(w):
    """Whole points that add up to 100."""
    raw = 100 * w / w.sum()
    p = np.floor(raw).astype(int)
    for i in np.argsort(p - raw)[:100 - p.sum()]:
        p[i] += 1
    return p


def choose(f):
    data = {T: sample(f, T) for T in DEV}
    table = defaultdict(list)
    for T, (names, X, y, _) in data.items():
        others = [data[t] for t in DEV if t != T]
        w = learn(np.vstack([d[1] for d in others]), np.concatenate([d[2] for d in others]))
        for name, s in {'equal points': X.sum(1), 'learned points': X @ as_points(w), 'largest imports first': X[:, 0],
                        'largest exports first': X[:, SIGNALS.index('exports')]}.items():
            table[name].append((T, len(y), int(y.sum()), *quality(s, y)))
    mean = {k: (float(np.mean([r[3] for r in v])), float(np.mean([r[4] for r in v]))) for k, v in table.items()}
    for k, v in table.items():
        print(f'{k:24} top {TOP}: {mean[k][0]:.1f} hits, average precision {mean[k][1]:.3f}   by year {[r[3] for r in v]}')
    print('products and hits per year', [(r[0], r[1], r[2]) for r in table['equal points']])
    best = 'learned points' if mean['learned points'][1] > mean['equal points'][1] else 'equal points'
    w = learn(np.vstack([d[1] for d in data.values()]), np.concatenate([d[2] for d in data.values()]))
    points = as_points(w if best == 'learned points' else np.ones(len(SIGNALS)))
    POINTS.write_text(json.dumps({'chosen': best, 'points': dict(zip(SIGNALS, map(int, points))), 'learned_on': DEV,
                                  'development': {k: {'hits': v[0], 'average_precision': round(v[1], 3)} for k, v in mean.items()}}, indent=1))
    print('chosen:', best, dict(zip(SIGNALS, points)))


def frozen():
    s = json.loads(POINTS.read_text())
    return s, np.array([s['points'][k] for k in SIGNALS])


def test(f):
    saved, points = frozen()
    if 'test' in saved:
        print('Already tested once. The result stays:', json.dumps(saved['test'], indent=1))
        return
    names, X, y, sig = sample(f, TEST)
    ways = {'our score': X @ points, 'largest imports first': X[:, 0], 'largest exports first': X[:, SIGNALS.index('exports')]}
    rng, n = np.random.default_rng(7), len(y)
    draws = [rng.integers(0, n, n) for _ in range(2000)]
    hits = {k: np.array([quality(s[d], y[d])[0] for d in draws]) for k, s in ways.items()}
    out = {'products': n, 'came_true': int(y.sum()), 'by_chance': round(TOP * y.mean(), 1), 'ways': {}}
    for k, s in ways.items():
        h, ap = quality(s, y)
        out['ways'][k] = {'hits': h, 'average_precision': round(ap, 3), 'range': [int(v) for v in np.percentile(hits[k], [2.5, 97.5])]}
        if k != 'our score':
            d = hits['our score'] - hits[k]
            out['ways'][k]['ours_minus_this'] = [int(v) for v in np.percentile(d, [2.5, 97.5])]
    fresh = np.array([sig[p]['exports'] < 100_000 for p in names])
    out['barely_exported_before'] = {'products': int(fresh.sum()), 'came_true': int(y[fresh].sum()),
                                     **{k: quality(np.where(fresh, s, -1), y * fresh)[0] for k, s in ways.items()}}
    order = np.argsort(-ways['our score'], kind='stable')[:TOP]
    zero = (0.0, 0.0, 0.0)
    avg = lambda p, ys: round(sum(f['year'].get((p, q), zero)[2] for q in ys) / 3)
    out['top'] = [{'product': names[i], 'came_true': bool(y[i]), 'exports_before': avg(names[i], range(TEST - 2, TEST + 1)),
                   'exports_later': avg(names[i], range(TEST + 4, TEST + 7))} for i in order]
    saved['test'] = out
    POINTS.write_text(json.dumps(saved, indent=1))
    print(json.dumps({k: v for k, v in out.items() if k != 'top'}, indent=1))


def today(f):
    saved, points = frozen()
    T = max(y for _, y in f['year'])
    sig = signals(f, T)
    names, X = places(sig)
    score = X @ points
    with db.connect() as con:
        con.execute('drop table if exists gap.ranking; create table gap.ranking (product text primary key, year int, place int, score float, signals jsonb)')
        for n, i in enumerate(np.argsort(-score, kind='stable'), 1):
            p = names[i]
            con.execute('insert into gap.ranking values (%s,%s,%s,%s,%s)', [p, T, n, round(float(score[i]), 1), json.dumps(
                {**sig[p], 'places': dict(zip(SIGNALS, map(lambda v: round(float(v), 3), X[i])))})])
    print(f'{len(names)} products ranked with data up to {T}')


if __name__ == '__main__':
    data = facts()
    choose(data) if '--learn' in sys.argv else test(data) if '--test' in sys.argv else today(data)
