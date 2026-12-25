"""Step 5: writes the one small file the app reads, app/data.json. It is replaced only when it is complete."""
import json, sys
from collections import defaultdict
from pathlib import Path
from . import db, rank, sources, store
from .web import EUROSTAT

OUT = Path(__file__).resolve().parent.parent / 'app' / 'data.json'
FIRST = 2010


def link(codes, flow=1, partner='WORLD', reporter='XK', since=FIRST):
    return (f'{EUROSTAT}/sdmx/2.1/data/DS-059341/A.{reporter}.{partner}.{codes}.{flow}.VALUE_EUR+QUANTITY_KG'
            f'?startPeriod={since}&format=SDMX-CSV')


def main():
    with db.connect() as con:
        q = lambda s, *a: con.execute(s, a).fetchall()
        last = q('select max(year) from gap.product_year')[0][0]
        three = (last - 2, last - 1, last)
        years = list(range(FIRST, last + 1))
        year = {(p, y): r for p, y, *r in q('select product, year, import_eur, import_kg, export_eur, price_kg, ask_import_eur from gap.product_year where year >= %s', FIRST)}
        names = dict(q("select product, measure from gap.trade where source = 'product_names'"))
        ranking = {p: (n, s, g) for p, n, s, g in q('select product, place, score, signals from gap.ranking')}
        sellers, near = defaultdict(list), {}
        for p, c, e, k in q('select product, partner, sum(eur), sum(kg) from gap.product_seller where year = any(%s) group by 1, 2 order by 3 desc', list(three)):
            sellers[p].append((c, e, k))
        fine = defaultdict(list)
        for p, f, e, k in q('select product, fine, sum(eur) / 3, sum(kg) / 3 from gap.fine_year where year = any(%s) group by 1, 2 order by 3 desc', list(three)):
            fine[p].append([f, names.get(f, ''), round(e), round(e / k, 2) if k and k > 1000 else None])
        # both sides of the same trade, only for countries that report it
        mirror = {p: (a, b) for p, a, b in q('''select m.product, sum(m.eur) / 3, sum(coalesce(s.eur, 0)) / 3 from
            (select distinct partner from gap.mirror_year where year = %s) r join gap.mirror_year m using (partner)
            left join gap.product_seller s on s.product = m.product and s.partner = m.partner and s.year = m.year where m.year = any(%s) group by 1''', last, list(three))}
        months = defaultdict(dict)
        for p, m, e in q('select product, month, import_eur from gap.product_month where import_eur is not null'):
            months[p][m] = e
        newest = max(m for v in months.values() for m in v)
        upto = int(newest[5:])
        so_far = lambda p, y: sum(months[p].get(f'{y}-{m:02}', 0) for m in range(1, upto + 1))
        grown, made = defaultdict(dict), defaultdict(list)
        for p, y, t in q('select product, year, tons from gap.grown_here'):
            grown[p][y] = round(t)
        for p, k, y in q('select product, kind, max(year) from gap.made_here group by 1, 2'):
            made[p].append([k, y])
        products = []
        for p, en, sq, kind, out in q('select product, name_en, name_sq, kind, ruled_out from gap.products order by 1'):
            r = [year.get((p, y), [0, 0, 0, None, None]) for y in years]
            size = sum(x[0] for x in r[-3:]) / 3
            if size < 1e6:
                continue
            total = sum(e for _, e, _ in sellers[p]) or 1
            item = dict(id=p, en=en, sq=sq, text=names.get(p, ''), kind=kind, out=out or None, size=round(size),
                        eur=[round(x[0]) for x in r], kg=[round(x[1]) for x in r], sold=[round(x[2]) for x in r],
                        price=[round(x[3], 3) if x[3] else None for x in r], agency=round(r[-1][4]) if r[-1][4] is not None else None,
                        sellers=[[c, round(e / total, 4), round(e / k, 2) if k and k > 1000 and p != '2716' else None] for c, e, k in sellers[p][:6]],
                        fine=fine[p][:5], mirror=[round(v) for v in mirror[p]] if p in mirror else None,
                        now=[round(so_far(p, last)), round(so_far(p, last + 1))], grown=grown.get(p), made=made.get(p))
            if p in ranking:
                n, score, sig = ranking[p]
                item.update(place=n, score=score, places=[sig['places'][s] for s in rank.SIGNALS],
                            growth=round(sig['growth'], 4), steady=round(sig['steady'], 3), related=round(sig['related']),
                            makers=sig['makers'], near=round(sig['near'], 4))
            products.append(item)
        health = [dict(zip(('source', 'what', 'owner', 'site', 'terms', 'files', 'rows', 'checked', 'site_date', 'newest', 'refused', 'down'),
                           [v.isoformat() if hasattr(v, 'isoformat') else v for v in h])) for h in q('select * from gap.source_health order by rows desc')]
        total = [round(v) for (v,) in q("select sum(value) from gap.trade where source = 'xk_world' and product = 'TOTAL' and flow = '1' and measure = 'VALUE_EUR' and period::int >= %s group by period order by period", FIRST)]
        sold = [round(v) for (v,) in q("select sum(value) from gap.trade where source = 'xk_world' and product = 'TOTAL' and flow = '2' and measure = 'VALUE_EUR' and period::int >= %s group by period order by period", FIRST)]
        moved = q("select year, sum(first_eur), sum(final_eur) from gap.first_vs_final where flow = '1' group by 1 order by 1")
        revised = q('select count(*) from gap.revisions')[0][0]
    if len(products) < 400 or len(ranking) < 300:
        sys.exit(f'Only {len(products)} products and {len(ranking)} ranked: not published, the app keeps its last file.')
    saved, points = rank.frozen()
    data = dict(made=store.now(), last=last, years=years, newest=newest, total=total, sold=sold, signals=rank.SIGNALS, points=[int(v) for v in points],
                test=saved.get('test'), development=saved['development'], peers=list(sources.PEERS), products=products, health=health,
                first_vs_final=[[y, round(a), round(b)] for y, a, b in moved], revised=revised,
                links=dict(eurostat=link('{code}'), sellers=link('{code}', partner='', since=last - 2), peers=link('{code}', '1+2', reporter='+'.join(sources.PEERS), since=last - 2),
                           mirror=link('{code}', 2, 'XK', '', last - 2), months=link('{code}').replace('/A.', '/M.').replace(f'={FIRST}', f'={last}-01'),
                           agency='https://askdata.rks-gov.net/pxweb/en/ASKdata/ASKdata__External%20trade__Yearly%20indicators/tab07.px/'))
    tmp = OUT.with_suffix('.tmp')
    tmp.write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')), encoding='utf8')
    tmp.replace(OUT)
    print(f'{len(products)} products, {OUT.stat().st_size / 1e6:.2f} MB')


if __name__ == '__main__':
    main()
