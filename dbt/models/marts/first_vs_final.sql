-- The agency first publishes months, later a final year. This is how much the number moved
with first as (select product as chapter, flow, left(period, 4)::int as year, sum(value) as first_eur, count(distinct period) as months
  from {{ ref('trade') }} where source in ('ask_month_in', 'ask_month_out') group by 1, 2, 3)
select chapter, first.flow, year, first_eur, f.value as final_eur, f.value - first_eur as moved_eur
from first join {{ ref('trade') }} f on f.source = 'ask_chapters' and f.product = chapter and f.flow = first.flow and f.period = year::text
where months = 12 and year <> 2018  -- 2018 is wrong at the source, see tests/chapters_wrong_at_the_source.sql
