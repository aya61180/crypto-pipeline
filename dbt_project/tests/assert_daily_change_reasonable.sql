select *
from {{ ref('fct_daily_metrics') }}
where abs(daily_change_pct) > 90