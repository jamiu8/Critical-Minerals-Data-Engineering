SELECT 
    *
FROM
    {{ source('trade', 'dim_cap_imp') }}