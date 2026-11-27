# Guía para armar el tablero en Power BI

El tablero se arma a mano en Power BI Desktop a partir de los CSV de `powerbi/datos/`.
Así el archivo `.pbix` queda hecho por quien lo presenta.

## 1. Modelo de datos

Importa los cinco CSV y crea estas relaciones (de uno a varios, filtro en una dirección):

| Desde | Hacia | Columna |
|---|---|---|
| `dim_producto` | `fact_demanda`, `fact_pronostico`, `fact_simulacion` | `sku` |
| `dim_semana` | `fact_demanda`, `fact_pronostico`, `fact_simulacion` | `semana` |

Marca `dim_semana` como tabla de fechas, con `semana` como columna de fecha.

## 2. Medidas DAX

Crea una tabla vacía `_Medidas` y agrega:

```DAX
Demanda kg = SUM ( fact_simulacion[demanda_kg] )

Atendido kg = SUM ( fact_simulacion[atendido_kg] )

Fill rate = DIVIDE ( [Atendido kg], [Demanda kg] )

Semanas con quiebre =
COUNTROWS ( FILTER ( fact_simulacion, fact_simulacion[perdido_kg] > 0 ) )

Inventario USD =
SUMX (
    fact_simulacion,
    fact_simulacion[inventario_final_kg] * RELATED ( dim_producto[costo_usd_kg] )
)

-- Promedio de las semanas del inventario valorizado de la selección
Inventario promedio USD =
AVERAGEX ( VALUES ( dim_semana[semana] ), [Inventario USD] )

Costo de lo vendido USD =
SUMX (
    fact_simulacion,
    fact_simulacion[atendido_kg] * RELATED ( dim_producto[costo_usd_kg] )
)

Rotación anual = DIVIDE ( [Costo de lo vendido USD], [Inventario promedio USD] )

Días de inventario = DIVIDE ( 365, [Rotación anual] )

Costo total USD =
SUM ( fact_simulacion[costo_mantener_usd] )
    + SUM ( fact_simulacion[costo_pedir_usd] )
    + SUM ( fact_simulacion[costo_quiebre_usd] )

Ahorro vs. actual % =
VAR actual =
    CALCULATE ( [Costo total USD], fact_simulacion[politica] = "Actual" )
VAR propuesta =
    CALCULATE ( [Costo total USD], fact_simulacion[politica] = "Propuesta" )
RETURN
    DIVIDE ( propuesta, actual ) - 1

WAPE pronóstico =
DIVIDE (
    SUMX ( fact_pronostico, ABS ( fact_pronostico[demanda_kg] - fact_pronostico[pronostico_kg] ) ),
    SUM ( fact_pronostico[demanda_kg] )
)
```

## 3. Páginas sugeridas

1. **Resumen.** Tarjetas de fill rate, inventario promedio, días de inventario y costo total, con
   `politica` en un segmentador. Un gráfico de barras del costo por componente y política.
2. **Inventario.** Líneas de `Inventario USD` por semana, con `politica` en la leyenda y un
   segmentador de `sku`. Agrega `temporada` como sombreado o como segmentador.
3. **Pronóstico.** Líneas de demanda real y pronóstico de 2025 por producto, con el WAPE y el método
   elegido de `dim_producto`.
4. **Política por producto.** Tabla con clase ABC, stock de seguridad, lote económico, fill rate y
   días de inventario por política.

## 4. Validación

Con el filtro de política en "Propuesta", el tablero debe mostrar los mismos indicadores que
`data/processed/resumen_politicas.csv`. Si no coinciden, revisa las relaciones del modelo.
