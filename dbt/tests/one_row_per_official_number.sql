select source, reporter, partner, product, flow, measure, period, count(*) from {{ ref('trade') }} group by 1, 2, 3, 4, 5, 6, 7 having count(*) > 1
