{{ config(severity='warn') }}
-- A price more than 5 times above or below the product's usual price is almost always a wrong weight
with usual as (select product, percentile_cont(0.5) within group (order by price_kg) as mid from {{ ref('product_year') }} where price_kg is not null and import_eur > 100000 group by 1)
select product, year, price_kg, mid, import_eur from {{ ref('product_year') }} join usual using (product)
where import_eur > 1000000 and (price_kg > 5 * mid or price_kg < mid / 5)
