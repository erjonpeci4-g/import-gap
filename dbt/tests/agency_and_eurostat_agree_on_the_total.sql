-- The two sources publish the same Kosovo customs data. Their yearly import totals must agree within half a percent
select year, sum(import_eur) as eurostat, sum(ask_import_eur) as agency from {{ ref('product_year') }} where year between 2010 and 2025
group by 1 having abs(sum(import_eur) - sum(ask_import_eur)) > 0.005 * sum(ask_import_eur)
