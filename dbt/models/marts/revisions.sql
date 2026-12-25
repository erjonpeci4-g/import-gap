-- Every official number that changed between two versions of the same file
with versions as (select source, part, mark, min(n) as n, min(at) as seen from raw.checks where status = 'new' group by 1, 2, 3),
pairs as (select *, lag(mark) over (partition by source, part order by n) as old_mark from versions),
new as (select p.seen, p.mark as pair, t.* from pairs p join raw.trade t using (source, part, mark) where old_mark is not null),
old as (select p.seen, p.mark as pair, t.source, t.part, t.reporter, t.partner, t.product, t.flow, t.measure, t.period, t.value
  from pairs p join raw.trade t on t.source = p.source and t.part = p.part and t.mark = p.old_mark)
select source, part, seen, reporter, partner, product, flow, measure, period, old.value as was, new.value as now
from new full join old using (source, part, pair, seen, reporter, partner, product, flow, measure, period)
where new.value is distinct from old.value
