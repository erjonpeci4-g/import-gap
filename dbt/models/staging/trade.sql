-- Every current official number, one row each
select t.source, t.reporter, t.partner, t.product, t.flow, t.measure, t.period, t.value, t.mark
from raw.trade t join {{ ref('current_files') }} f using (source, part, mark)
