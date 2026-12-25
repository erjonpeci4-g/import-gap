"""Step 1: ask each source what is new, check it against its contract, and keep the exact copy.

python -m pipeline.fetch                    only what changed since last time
python -m pipeline.fetch --full             ask again for every year
python -m pipeline.fetch --years 2012-2014  refill some years
python -m pipeline.fetch --only peers,mirror

The two sites run side by side, each gets one request at a time. A site that is down never stops the other.
"""
import argparse, sys, threading, time
from concurrent.futures import ThreadPoolExecutor
from urllib.parse import quote
from . import contracts, sources, store, web

lock = threading.Lock()


def site_dates():
    """When each site says its tables last changed."""
    out = {}
    for folder in ('Yearly indicators', 'Monthly indicators'):
        try:
            for t in web.call(sources.ASK.format(lang='en') + quote('External trade/' + folder)).json():
                out[folder + '/' + t['id']] = t['updated']
        except web.SourceDown as e:
            print('  !', e)
    try:
        out['eurostat'] = web.call(f'{web.EUROSTAT}/statistics/1.0/data/DS-059341?format=JSON&freq=A&reporter=XK&partner=WORLD'
                                   '&product=TOTAL&flow=1&indicators=VALUE_EUR&time=2024').json()['updated']
    except web.SourceDown as e:
        print('  !', e)
    return out


TABLE = {'ask_import': 'Yearly indicators/tab07.px', 'ask_export': 'Yearly indicators/tab06.px',
         'ask_chapters': 'Yearly indicators/tab03.px', 'ask_month_in': 'Monthly indicators/04_imp_kap.px',
         'ask_month_out': 'Monthly indicators/03_exp_kap.px', 'ask_countries': 'Monthly indicators/07_imp_country.px'}


def wanted(source, dates, lines, args):
    """The parts worth asking for: missing ones, and recent ones when the site changed. One old year is rechecked each time."""
    names, stamp = sources.parts(source), dates.get(TABLE.get(source, 'eurostat'))
    if args.years:
        a, _, b = args.years.partition('-')
        return [p for p in names if p == 'all' or a <= p <= (b or a)], stamp
    if args.full:
        return names, stamp
    done = {p: store.last_good(source, p, lines) for p in names}
    todo = [p for p in names if not done[p]]
    changed = [p for p in names if done[p] and done[p].get('site_date') != stamp]
    recent = [p for p in changed if p in names[-3:]]
    oldest = sorted((p for p in changed if p not in recent), key=lambda p: done[p]['at'])[:1]
    return todo + recent + oldest, stamp


def one(source, part, stamp, codes, lines):
    _, _, get, read = sources.SOURCES[source]
    t = time.time()
    try:
        url, raw = get(part, codes)
        rows = read(raw)
    except web.SourceDown as e:
        return dict(status='down', why=str(e))
    except (ValueError, KeyError, StopIteration, UnicodeDecodeError) as e:
        return dict(status='refused', why=[f'cannot be read: {type(e).__name__} {e}'])
    mark, before = store.fingerprint(rows), store.last_good(source, part, lines)
    problems = contracts.broken(contracts.load(source), rows, before and before['rows'])
    found = dict(mark=mark, rows=len(rows), url=url[:400], site_date=stamp, seconds=round(time.time() - t, 1))
    if problems:
        store.keep(source, part + '-refused', raw, mark)
        return dict(found, status='refused', why=problems)
    if before and before['mark'] == mark:
        return dict(found, status='same')
    store.keep(source, part, raw, mark)
    return dict(found, status='new')


def codes_from_ask():
    """The four-digit product codes the statistics agency uses, taken from our last good copy."""
    good = store.last_good('ask_import', 'all')
    if not good:
        return None
    rows = sources.SOURCES['ask_import'][3](store.read('ask_import', 'all', good['mark']))
    return sorted({r[2] for r in rows if r[2] < '9800'})


def run(site, dates, args, ready):
    results = []
    if site == 'eurostat':
        ready.wait()
    codes = codes_from_ask() if site == 'eurostat' else None
    for source, (where, *_) in sources.SOURCES.items():
        if where != site or (args.only and source not in args.only.split(',')):
            continue
        if site == 'eurostat' and not codes:
            print('  ! no product codes yet, skipping', source)
            continue
        lines = store.manifest()
        parts, stamp = wanted(source, dates, lines, args)
        for part in parts:
            r = one(source, part, stamp, codes, lines)
            with lock:
                store.note(source=source, part=part, **r)
                print(f'  {source:14} {part:5} {r["status"]:8} {r.get("rows", 0):>8,} rows {r.get("seconds", 0):>6}s {r.get("why", "")}', flush=True)
            results.append(r['status'])
        if not parts:
            print(f'  {source:14} nothing new')
        if source == 'ask_export':
            ready.set()
    if site == 'ask':
        ready.set()
    return results


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--full', action='store_true')
    ap.add_argument('--years')
    ap.add_argument('--only')
    args = ap.parse_args()
    dates, ready = site_dates(), threading.Event()
    if codes_from_ask():
        ready.set()
    with ThreadPoolExecutor(2) as pool:
        jobs = [pool.submit(run, site, dates, args, ready) for site in ('ask', 'eurostat')]
        done = [s for j in jobs for s in j.result()]
    print({s: done.count(s) for s in sorted(set(done))} or 'nothing new')
    if done and not {'new', 'same'} & set(done):
        sys.exit('No source answered with usable data. The last good copies are untouched.')


if __name__ == '__main__':
    main()
