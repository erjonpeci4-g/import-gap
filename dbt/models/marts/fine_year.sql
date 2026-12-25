-- The 6-digit products inside each 4-digit one
select left(product, 4) as product, product as fine, period::int as year,
  coalesce(sum(value) filter (where measure = 'VALUE_EUR'), 0) as eur, coalesce(sum(value) filter (where measure = 'QUANTITY_KG'), 0) as kg
from {{ ref('trade') }} where source = 'xk_world' and flow = '1' and product ~ '^\d{6}$' group by 1, 2, 3
