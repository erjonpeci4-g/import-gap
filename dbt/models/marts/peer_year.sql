select product, reporter, period::int as year,
  coalesce(sum(value) filter (where flow = '2'), 0) as export_eur, coalesce(sum(value) filter (where flow = '1'), 0) as import_eur
from {{ ref('trade') }} where source = 'peers' group by 1, 2, 3
