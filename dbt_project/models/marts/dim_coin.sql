with ranked as (

    select
        coin_id,
        symbol,
        coin_name,
        extracted_at,
        row_number() over (
            partition by coin_id order by extracted_at desc
        ) as row_num,
        min(extracted_at) over (partition by coin_id) as first_seen_at,
        max(extracted_at) over (partition by coin_id) as last_seen_at
    from {{ ref('stg_crypto_prices') }}

)

select
    coin_id,
    symbol,
    coin_name,
    first_seen_at,
    last_seen_at
from ranked
where row_num = 1