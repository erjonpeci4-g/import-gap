-- How fresh and complete each source is
select c.source, c.what, c.owner, c.site, c.terms, count(f.part) as files, sum(f.rows) as rows, max(f.checked_at) as last_checked,
  max(f.site_date) as site_date, (select max(period) from {{ ref('trade') }} t where t.source = c.source) as newest_period,
  (select count(*) from raw.checks k where k.source = c.source and k.status = 'refused') as refused,
  (select count(*) from raw.checks k where k.source = c.source and k.status = 'down') as down
from raw.contracts c left join {{ ref('current_files') }} f using (source) group by 1, 2, 3, 4, 5
