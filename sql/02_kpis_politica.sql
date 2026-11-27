-- Indicadores de cada política en 2025, por producto.
-- Rotación = costo de lo vendido / inventario promedio valorizado.
-- Fill rate = kg atendidos / kg demandados.
SELECT
    s.politica,
    s.sku,
    p.producto,
    ROUND(SUM(s.atendido_kg) * 1.0 / SUM(s.demanda_kg), 4)                  AS fill_rate,
    SUM(CASE WHEN s.perdido_kg > 0 THEN 1 ELSE 0 END)                       AS semanas_con_quiebre,
    ROUND(AVG(s.inventario_final_kg) * p.costo_usd_kg, 0)                   AS inventario_promedio_usd,
    ROUND(SUM(s.atendido_kg) * p.costo_usd_kg
          / NULLIF(AVG(s.inventario_final_kg) * p.costo_usd_kg, 0), 2)      AS rotacion_anual,
    ROUND(365.0 * AVG(s.inventario_final_kg) * p.costo_usd_kg
          / NULLIF(SUM(s.atendido_kg) * p.costo_usd_kg, 0), 1)              AS dias_inventario,
    SUM(s.pedido_realizado)                                                 AS pedidos,
    ROUND(SUM(s.costo_mantener_usd), 0)                                     AS costo_mantener_usd,
    ROUND(SUM(s.costo_pedir_usd), 0)                                        AS costo_pedir_usd,
    ROUND(SUM(s.costo_quiebre_usd), 0)                                      AS costo_quiebre_usd,
    ROUND(SUM(s.costo_mantener_usd + s.costo_pedir_usd + s.costo_quiebre_usd), 0) AS costo_total_usd
FROM simulacion s
JOIN productos p USING (sku)
GROUP BY s.politica, s.sku
ORDER BY s.sku, s.politica;
