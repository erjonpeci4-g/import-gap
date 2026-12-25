-- From 2013 on, the selling countries must add up to the total for every product
select s.product, s.year, sum(s.eur) as sellers, max(p.import_eur) as total from {{ ref('product_seller') }} s join {{ ref('product_year') }} p using (product, year)
where s.year >= 2013 group by 1, 2 having abs(sum(s.eur) - max(p.import_eur)) > greatest(0.01 * max(p.import_eur), 1000)
