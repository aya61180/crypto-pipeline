select *
from {{ ref('fct_daily_prices') }}
where low_price <= 0
   or high_price <= 0
   