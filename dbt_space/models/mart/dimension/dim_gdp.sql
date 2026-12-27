SELECT 
    *
FROM
    {{ source('revenue', 'dim_gdp') }}