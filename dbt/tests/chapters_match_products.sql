-- The agency's chapter table and product table hold the same imports, so their years must agree within 1%.
-- 2018 is left out: that year is wrong at the source (see chapters_wrong_at_the_source) and never used.
with c as (select period::int as year, sum(value) as chapters from {{ ref('trade') }} where source = 'ask_chapters' and flow = '1' group by 1),
p as (select year, sum(ask_import_eur) as products from {{ ref('product_year') }} group by 1)
select * from c join p using (year) where year <> 2018 and abs(chapters - products) > 0.01 * products
