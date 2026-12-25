{{ config(severity='warn') }}
-- Stays a warning until the agency repairs it: its 2018 chapter table adds up to EUR 14.4 billion, its product table to 3.3
with c as (select period::int as year, sum(value) as chapters from {{ ref('trade') }} where source = 'ask_chapters' and flow = '1' group by 1),
p as (select year, sum(ask_import_eur) as products from {{ ref('product_year') }} group by 1)
select * from c join p using (year) where year = 2018 and abs(chapters - products) > 0.01 * products
