with daily as (

    select
        coin_id,
        price_date,
        close_price,
        avg_volume_24h
    from {{ ref('fct_daily_prices') }}

),

with_prev as (

    select
        *,
        lag(close_price) over (
            partition by coin_id order by price_date
        ) as prev_close,
        lag(price_date) over (
            partition by coin_id order by price_date
        ) as prev_date
    from daily

),

with_pct as (

    select
        coin_id,
        price_date,
        close_price,
        avg_volume_24h,
        case
            when prev_close is not null
             and prev_close > 0
             and prev_date = price_date - 1
            then (close_price - prev_close) / prev_close * 100
        end as daily_change_pct
    from with_prev

)

select
    coin_id,
    price_date,
    close_price,
    avg_volume_24h,
    daily_change_pct,
    avg(close_price) over (
        partition by coin_id order by price_date
        rows between 6 preceding and current row
    ) as ma_7d,
    avg(close_price) over (
        partition by coin_id order by price_date
        rows between 29 preceding and current row
    ) as ma_30d,
    stddev_samp(daily_change_pct) over (
        partition by coin_id order by price_date
        rows between 6 preceding and current row
    ) as volatility_7d
from with_pct