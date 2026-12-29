SELECT 
    *
FROM
    {{ source('dates', 'dim_date') }}