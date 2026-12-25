select product, period as month, sum(value) filter (where flow = '1' and measure = 'VALUE_EUR') as import_eur,
  sum(value) filter (where flow = '1' and measure = 'QUANTITY_KG') as import_kg, sum(value) filter (where flow = '2' and measure = 'VALUE_EUR') as export_eur
from {{ ref('trade') }} where source = 'xk_months' group by 1, 2
