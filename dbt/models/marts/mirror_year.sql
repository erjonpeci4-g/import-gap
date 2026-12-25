-- The same trade seen from the other side: what each country says it sold to Kosovo
select product, reporter as partner, period::int as year,
  coalesce(sum(value) filter (where measure = 'VALUE_EUR'), 0) as eur, coalesce(sum(value) filter (where measure = 'QUANTITY_KG'), 0) as kg
from {{ ref('trade') }} where source = 'mirror' and reporter ~ '^[A-Z]{2}$' and reporter not in ('EU', 'EA')
group by 1, 2, 3
