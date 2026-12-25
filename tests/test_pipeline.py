"""Runs without internet or database."""
import json
import numpy as np
import pytest
from pipeline import contracts, fetch, rank, sources, store, web


def row(product='1905', value=1.0, period='2024', flow='1', partner='WORLD'):
    return ('XK', partner, product, flow, 'VALUE_EUR', period, value)


RULES = {'min_rows': 2, 'max_drop': 0.2, 'product_pattern': r'\d{4}', 'must_have': ['1905'], 'allowed': {'flow': ['1']}}


@pytest.mark.parametrize('rows, says', [
    ([row()], 'at least 2'), ([row(), row()], 'twice'), ([row(), row('2201', -5)], 'negative'),
    ([row(), row('22AB')], 'strange'), ([row('2201'), row('2202')], '1905 is missing'), ([row(), row('2201', flow='7')], 'unknown flow')])
def test_contract_refuses(rows, says):
    assert any(says in p for p in contracts.broken(RULES, rows))


def test_contract_accepts_and_sees_a_shrinking_file():
    good = [row(), row('2201')]
    assert contracts.broken(RULES, good) == []
    assert 'last good copy' in contracts.broken(RULES, good, before=100)[0]


def test_every_source_has_a_contract():
    for name in sources.SOURCES:
        assert {'what', 'source', 'site', 'terms', 'min_rows'} <= contracts.load(name).keys()


def test_same_numbers_same_mark():
    a, b = row(), row('2201')
    assert store.fingerprint([a, b]) == store.fingerprint([b, a]) != store.fingerprint([a, row('2201', 2)])


@pytest.fixture
def desk(tmp_path, monkeypatch):
    """A made-up source whose answer the test can change."""
    monkeypatch.setattr(store, 'ROOT', tmp_path)
    monkeypatch.setattr(contracts, 'load', lambda s: RULES)
    say = {'rows': [row(), row('2201')]}

    def get(part, codes):
        if say['rows'] is None:
            raise web.SourceDown('no answer')
        return 'http://x', json.dumps(say['rows']).encode()
    monkeypatch.setitem(sources.SOURCES, 'fake', ('ask', None, get, lambda raw: [tuple(r) for r in json.loads(raw)]))

    def go():
        r = fetch.one('fake', 'all', 'today', None, store.manifest())
        store.note(source='fake', part='all', **r)
        return r['status']
    return say, go


def test_twice_is_the_same_and_changes_are_kept(desk):
    say, go = desk
    assert (go(), go()) == ('new', 'same')
    first = store.last_good('fake', 'all')['mark']
    say['rows'] = [row(), row('2201', 9)]
    assert go() == 'new'
    assert store.path_of('fake', 'all', first).exists() and store.last_good('fake', 'all')['mark'] != first


def test_bad_or_missing_answers_keep_the_last_good_copy(desk):
    say, go = desk
    go()
    good = store.last_good('fake', 'all')['mark']
    say['rows'] = None
    assert go() == 'down'
    say['rows'] = [row()]
    assert go() == 'refused'
    assert store.last_good('fake', 'all')['mark'] == good


def world():
    rng = np.random.default_rng(1)
    years = range(2004, 2026)
    products = [f'{c}0{i}' for c in range(20, 60) for i in range(1, 4)]
    return {'year': {(p, y): (float(rng.uniform(2e6, 9e6)), float(rng.uniform(1e5, 9e6)), float(rng.uniform(0, 1e6))) for p in products for y in years},
            'peer': {(p, c, y): (float(rng.uniform(0, 9e6)), 1e6) for p in products for c in sources.PEERS for y in years},
            'near': __import__('collections').defaultdict(float), 'out': {}, 'products': products}


def test_the_score_never_sees_the_future():
    f = world()
    before = rank.signals(f, 2015)
    for (p, y) in list(f['year']):
        if y > 2015:
            f['year'][p, y] = (1e12, 1.0, 1e12)
    for k in list(f['peer']):
        if k[2] > 2015:
            f['peer'][k] = (1e12, 0.0)
    assert rank.signals(f, 2015) == before


def test_places_share_equal_values_and_points_add_up():
    f = world()
    names, X = rank.places(rank.signals(f, 2015))
    assert 0 <= X.min() and X.max() <= 1
    assert len(set(X[:, rank.SIGNALS.index('near')])) == 1
    assert rank.as_points(np.array([1, 2, 3, 0, 0, 1, 1, 0.5])).sum() == 100


def test_came_true_needs_both_double_and_a_real_amount():
    f = {'year': {}}
    def put(before, later):
        for y in (2017, 2018, 2019): f['year']['1905', y] = (5e6, 1, before)
        for y in (2023, 2024, 2025): f['year']['1905', y] = (5e6, 1, later)
        return rank.came_true(f, '1905', 2019)
    assert put(0, 300_000) and not put(0, 200_000) and not put(1e6, 1.9e6) and put(1e6, 2e6)
    for y in (2023, 2024, 2025): f['year']['1905', y] = (0, 0, 0)
    assert rank.came_true(f, '1905', 2019) is None


def test_factory_year_comes_from_the_data_not_the_title():
    table = {'title': '2023', 'id': ['k', 'y', 'u', 'w'], 'size': [1, 1, 1, 1], 'value': [5], 'dimension': {
        'k': {'category': {'index': {'0': 0}, 'label': {'0': '2351 Cement'}}}, 'y': {'category': {'index': {'a': 0}, 'label': {'a': '2022'}}},
        'u': {'category': {'index': {'0': 0}, 'label': {'0': 'Tons'}}}, 'w': {'category': {'index': {'0': 0}, 'label': {'0': 'Quantity produced'}}}}}
    assert sources.factory_rows(json.dumps({'t': table}).encode()) == [('XK', 'HOME', '2351', 'made', 'Tons', '2022', 5)]
