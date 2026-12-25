-- One product in one year: Kosovo's own figures from Eurostat (with weight) beside the statistics agency's
with eu as (
  select product, period::int as year,
    sum(value) filter (where flow = '1' and measure = 'VALUE_EUR') as import_eur,
    sum(value) filter (where flow = '1' and measure = 'QUANTITY_KG') as import_kg,
    sum(value) filter (where flow = '2' and measure = 'VALUE_EUR') as export_eur,
    sum(value) filter (where flow = '2' and measure = 'QUANTITY_KG') as export_kg
  from {{ ref('trade') }} where source = 'xk_world' and product ~ '^\d{4}$' group by 1, 2),
ask as (
  select product, period::int as year, sum(value) filter (where flow = '1') as ask_import_eur, sum(value) filter (where flow = '2') as ask_export_eur
  from {{ ref('trade') }} where source in ('ask_import', 'ask_export') group by 1, 2),
merged as (select product, year, coalesce(import_eur, 0) as import_eur, coalesce(import_kg, 0) as import_kg,
  coalesce(export_eur, 0) as export_eur, coalesce(export_kg, 0) as export_kg, ask_import_eur, ask_export_eur,
  case when import_kg >= 1000 then import_eur / import_kg end as raw_price
  from eu full join ask using (product, year)),
usual as (select product, percentile_cont(0.5) within group (order by raw_price) as mid from merged where import_eur > 100000 group by 1)
-- A price 5 times off the product's usual one means a wrong weight, and electricity has no weight: no price is shown then
select merged.*, case when product <> '2716' and raw_price between mid / 5 and mid * 5 then raw_price end as price_kg
from merged left join usual using (product)
