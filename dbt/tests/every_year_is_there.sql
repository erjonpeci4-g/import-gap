select y from generate_series(2004, (select max(year) from {{ ref('product_year') }})) y
where (select count(*) from {{ ref('product_year') }} where year = y and import_eur > 0) < 900
