select
    coin_id,
    price_date,
    count(*) as nb
from {{ ref('fct_daily_prices') }}
group by coin_id, price_date
having count(*) > 1