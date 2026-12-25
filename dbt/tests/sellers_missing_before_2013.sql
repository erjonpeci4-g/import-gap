{{ config(severity='warn') }}
-- Known gap in the official file: in 2011 and 2012 the country is missing for some goods, most of all electricity (EUR 54.7m and 45.4m)
select s.product, s.year, sum(s.eur) as sellers, max(p.import_eur) as total from {{ ref('product_seller') }} s join {{ ref('product_year') }} p using (product, year)
where s.year < 2013 group by 1, 2 having abs(sum(s.eur) - max(p.import_eur)) > greatest(0.01 * max(p.import_eur), 1000)
