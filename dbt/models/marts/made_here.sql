-- Kinds of factory in Kosovo that reported making something, matched to products by Eurostat's own list.
-- Only the kind of factory is known, not the exact product, so the app says "goods of this kind".
with map as (select product, measure as kind, value / sum(value) over (partition by product) as part from {{ ref('trade') }} where source = 'industry_map')
select distinct m.product, m.kind, f.period::int as year, m.part from map m join {{ ref('trade') }} f on f.source = 'factories' and f.product = m.kind where m.part >= 0.3
