-- Every official number that changed between two versions of the same file
with versions as (select source, part, mark, min(n) as n, min(at) as seen from raw.checks where status = 'new' group by 1, 2, 3),
pairs as (select *, lag(mark) over (partition by source, part order by n) as old_mark from versions)
select p.source, p.part, p.seen, coalesce(a.reporter, b.reporter) as reporter, coalesce(a.partner, b.partner) as partner,
  coalesce(a.product, b.product) as product, coalesce(a.flow, b.flow) as flow, coalesce(a.measure, b.measure) as measure,
  coalesce(a.period, b.period) as period, b.value as was, a.value as now
from pairs p cross join lateral (
  (select reporter, partner, product, flow, measure, period from raw.trade where source = p.source and part = p.part and mark = p.mark
   union select reporter, partner, product, flow, measure, period from raw.trade where source = p.source and part = p.part and mark = p.old_mark)) k
left join raw.trade a on a.source = p.source and a.part = p.part and a.mark = p.mark and (a.reporter, a.partner, a.product, a.flow, a.measure, a.period) = (k.reporter, k.partner, k.product, k.flow, k.measure, k.period)
left join raw.trade b on b.source = p.source and b.part = p.part and b.mark = p.old_mark and (b.reporter, b.partner, b.product, b.flow, b.measure, b.period) = (k.reporter, k.partner, k.product, k.flow, k.measure, k.period)
where p.old_mark is not null and a.value is distinct from b.value
