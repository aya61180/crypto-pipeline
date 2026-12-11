with prices as (

    select
        coin_id,
        (extracted_at at time zone 'UTC')::date as price_date,
        price_usd,
        market_cap_usd,
        volume_24h_usd,
        row_number() over (
            partition by coin_id, (extracted_at at time zone 'UTC')::date
            order by extracted_at asc
        ) as rn_first,
        row_number() over (
            partition by coin_id, (extracted_at at time zone 'UTC')::date
            order by extracted_at desc
        ) as rn_last
    from {{ ref('stg_crypto_prices') }}

)

select
    coin_id,
    price_date,
    max(price_usd) filter (where rn_first = 1)      as open_price,
    max(price_usd) filter (where rn_last = 1)       as close_price,
    max(price_usd)                                  as high_price,
    min(price_usd)                                  as low_price,
    avg(volume_24h_usd)                             as avg_volume_24h,
    max(market_cap_usd) filter (where rn_last = 1)  as close_market_cap,
    count(*)                                        as nb_snapshots
from prices
group by coin_id, price_date
