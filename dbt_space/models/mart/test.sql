    SELECT
        id,
        SUM(gdp_usd_m) FILTER (WHERE sector_id = '001') AS metal_ores_gdp,
        SUM(gdp_usd_m) FILTER (WHERE sector_id = '004') AS quarry_gdp,
        SUM(gdp_usd_m) FILTER (WHERE sector_id = '006') AS trade_gdp
    FROM
        {{ ref('fact_gdp')}} g
    GROUP BY id