{{ config(severity='warn') }}
-- A price more than 5 times above or below the product's usual price is almost always a wrong weight
with usual as (select product, percentile_cont(0.5) within group (order by raw_price) as mid from {{ ref('product_year') }} where raw_price is not null and import_eur > 100000 group by 1)
select product, year, raw_price, mid, import_eur from {{ ref('product_year') }} join usual using (product)
where import_eur > 1000000 and (raw_price > 5 * mid or raw_price < mid / 5)
