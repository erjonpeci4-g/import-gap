"""Needs the loaded database (docker compose up -d db). Skipped without it. Everything is rolled back."""
from pathlib import Path
import pytest
from pipeline import db

SQL = Path(__file__).resolve().parent.parent / 'dbt/target/compiled/import_gap/models/marts'


@pytest.fixture
def con():
    try:
        c = db.connect()
        c.execute('select 1 from gap.product_year limit 1')
    except Exception:
        pytest.skip('no loaded database')
    yield c
    c.rollback()
    c.close()


def test_a_corrected_number_shows_up_as_a_revision(con):
    mark = con.execute("select mark from gap.current_files where source = 'xk_world' and part = '2024'").fetchone()[0]
    con.execute("insert into raw.trade select source, part, 'corrected', reporter, partner, product, flow, measure, period, "
                "case when product = '1905' and flow = '1' and measure = 'VALUE_EUR' then value + 1000 else value end "
                "from raw.trade where source = 'xk_world' and part = '2024' and mark = %s", [mark])
    con.execute("insert into raw.checks (at, source, part, status, mark) values (now(), 'xk_world', '2024', 'new', 'corrected')")
    rows = con.execute((SQL / 'revisions.sql').read_text('utf8')).fetchall()
    found = [r for r in rows if r[0] == 'xk_world' and r[5] == '1905']
    assert len(found) == 1 and found[0][-1] - found[0][-2] == 1000
    now = con.execute("select value from gap.trade where source = 'xk_world' and product = '1905' and flow = '1' and measure = 'VALUE_EUR' and period = '2024'").fetchall()
    assert now == [(found[0][-1],)]


def test_nothing_is_loaded_twice(con):
    assert con.execute("select count(*) from (select 1 from raw.trade group by source, part, mark, reporter, partner, product, flow, measure, period having count(*) > 1) x").fetchone()[0] == 0


def test_the_app_file_matches_the_database(con):
    import json
    d = json.loads((Path(__file__).resolve().parent.parent / 'app/data.json').read_text('utf8'))
    for code in ('2201', '7308', '9403'):
        p = next(x for x in d['products'] if x['id'] == code)
        assert p['eur'][-1] == round(con.execute('select import_eur from gap.product_year where product = %s and year = %s', [code, d['last']]).fetchone()[0])
