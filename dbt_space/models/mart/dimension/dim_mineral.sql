SELECT 
    *
FROM
    {{ source('mineral', 'dim_mineral') }}