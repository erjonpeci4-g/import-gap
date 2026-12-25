{{ config(severity='warn') }}
select f.product, f.year, sum(f.eur) as fine, max(p.import_eur) as total from {{ ref('fine_year') }} f join {{ ref('product_year') }} p using (product, year)
group by 1, 2 having abs(sum(f.eur) - max(p.import_eur)) > greatest(0.02 * max(p.import_eur), 10000)
