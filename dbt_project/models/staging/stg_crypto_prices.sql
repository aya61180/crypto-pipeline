with source as (

    select * from {{ source('raw', 'crypto_prices') }}

),

cleaned as (

    select
        coin_id,
        upper(symbol)               as symbol,
        name                        as coin_name,
        price_usd,
        market_cap                  as market_cap_usd,
        volume_24h                  as volume_24h_usd,
        change_24h_pct,
        extracted_at
    from source
    where coin_id is not null
      and price_usd is not null
      and price_usd > 0

),

deduplicated as (

    select
        *,
        row_number() over (
            partition by coin_id, extracted_at
            order by extracted_at
        ) as row_num
    from cleaned

)

select
    coin_id,
    symbol,
    coin_name,
    price_usd,
    market_cap_usd,
    volume_24h_usd,
    change_24h_pct,
    extracted_at
from deduplicated
where row_num = 1