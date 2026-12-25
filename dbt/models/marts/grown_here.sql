select product, period::int as year, value as tons from {{ ref('trade') }} where source = 'farms'
