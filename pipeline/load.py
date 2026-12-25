"""Step 2: copy accepted files into Postgres, each version once. Every row keeps the mark of the file it came from."""
import json
from . import contracts, db, sources, store

TABLES = """
create schema if not exists raw;
create table if not exists raw.trade (source text, part text, mark text, reporter text, partner text, product text,
  flow text, measure text, period text, value double precision);
create index if not exists trade_file on raw.trade (source, part, mark);
drop table if exists raw.checks cascade;
create table raw.checks (n serial, at timestamptz, source text, part text, status text, mark text, rows int,
  url text, site_date text, seconds float, why text);
drop table if exists raw.contracts cascade;
create table raw.contracts (source text, what text, owner text, site text, terms text);
"""


def main():
    lines = store.manifest()
    with db.connect() as con:
        con.execute(TABLES)
        with con.cursor().copy('copy raw.checks (at, source, part, status, mark, rows, url, site_date, seconds, why) from stdin') as c:
            for m in lines:
                c.write_row([m['at'], m['source'], m['part'], m['status'], m.get('mark'), m.get('rows'), m.get('url'),
                             m.get('site_date'), m.get('seconds'), json.dumps(m['why']) if m.get('why') else None])
        for name in sources.SOURCES:
            k = contracts.load(name)
            con.execute('insert into raw.contracts values (%s,%s,%s,%s,%s)', [name, k['what'], k['source'], k['site'], k['terms']])
        there = set(con.execute('select distinct source, part, mark from raw.trade').fetchall())
        files = sorted({(m['source'], m['part'], m['mark']) for m in lines if m['status'] == 'new'} - there)
        total = 0
        for source, part, mark in files:
            rows = sources.SOURCES[source][3](store.read(source, part, mark))
            with con.cursor().copy('copy raw.trade from stdin') as c:
                for r in rows:
                    c.write_row((source, part, mark, *r))
            total += len(rows)
        print(f'{len(files)} new files, {total:,} rows loaded')
    with db.connect() as con:
        con.autocommit = True
        con.execute('analyze raw.trade')


if __name__ == '__main__':
    main()
