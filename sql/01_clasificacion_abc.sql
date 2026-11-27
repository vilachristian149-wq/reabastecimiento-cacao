-- Clasificación ABC por ventas de 2024.
-- A: productos que suman el primer 80 % de las ventas, B: hasta el 95 %, C: el resto.
WITH ventas AS (
    SELECT sku, SUM(ventas_usd) AS ventas_usd
    FROM demanda_semanal
    WHERE semana BETWEEN '2024-01-01' AND '2024-12-31'
    GROUP BY sku
),
acumulado AS (
    SELECT
        sku,
        ventas_usd,
        ventas_usd / SUM(ventas_usd) OVER () AS participacion,
        SUM(ventas_usd) OVER (ORDER BY ventas_usd DESC ROWS UNBOUNDED PRECEDING)
            / SUM(ventas_usd) OVER () AS participacion_acumulada
    FROM ventas
)
SELECT
    sku,
    ROUND(ventas_usd, 0) AS ventas_usd_2024,
    ROUND(participacion, 4) AS participacion,
    ROUND(participacion_acumulada, 4) AS participacion_acumulada,
    CASE
        WHEN participacion_acumulada - participacion < 0.80 THEN 'A'
        WHEN participacion_acumulada - participacion < 0.95 THEN 'B'
        ELSE 'C'
    END AS clase
FROM acumulado
ORDER BY ventas_usd DESC;
