-- Resumen de toda la cartera por política en 2025.
WITH base AS (
    SELECT s.*, p.costo_usd_kg
    FROM simulacion s
    JOIN productos p USING (sku)
),
inv AS (
    -- inventario promedio valorizado de la cartera: promedio semanal de la suma de productos
    SELECT politica, AVG(valor) AS inventario_promedio_usd
    FROM (
        SELECT politica, semana, SUM(inventario_final_kg * costo_usd_kg) AS valor
        FROM base
        GROUP BY politica, semana
    )
    GROUP BY politica
)
SELECT
    b.politica,
    ROUND(SUM(b.atendido_kg) * 1.0 / SUM(b.demanda_kg), 4)                       AS fill_rate,
    SUM(CASE WHEN b.perdido_kg > 0 THEN 1 ELSE 0 END)                            AS semanas_producto_con_quiebre,
    ROUND(i.inventario_promedio_usd, 0)                                          AS inventario_promedio_usd,
    ROUND(SUM(b.atendido_kg * b.costo_usd_kg) / i.inventario_promedio_usd, 2)    AS rotacion_anual,
    ROUND(365.0 * i.inventario_promedio_usd / SUM(b.atendido_kg * b.costo_usd_kg), 1) AS dias_inventario,
    SUM(b.pedido_realizado)                                                      AS pedidos,
    ROUND(SUM(b.costo_mantener_usd), 0)                                          AS costo_mantener_usd,
    ROUND(SUM(b.costo_pedir_usd), 0)                                             AS costo_pedir_usd,
    ROUND(SUM(b.costo_quiebre_usd), 0)                                           AS costo_quiebre_usd,
    ROUND(SUM(b.costo_mantener_usd + b.costo_pedir_usd + b.costo_quiebre_usd), 0) AS costo_total_usd
FROM base b
JOIN inv i USING (politica)
GROUP BY b.politica
ORDER BY b.politica;
