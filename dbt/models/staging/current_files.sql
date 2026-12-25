-- The newest accepted version of each file
select distinct on (source, part) source, part, mark, at as checked_at, url, site_date, rows
from raw.checks where status in ('new', 'same') order by source, part, n desc
