-- Who sells a product to Kosovo. Country groups (EU, euro area) are left out so nothing is counted twice
select product, period::int as year, partner,
  coalesce(sum(value) filter (where measure = 'VALUE_EUR'), 0) as eur, coalesce(sum(value) filter (where measure = 'QUANTITY_KG'), 0) as kg
from {{ ref('trade') }} where source = 'xk_partners' and partner ~ '^[A-Z]{2}$' and partner not in ('EU', 'EA')
group by 1, 2, 3
