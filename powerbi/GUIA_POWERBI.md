# Tablero de Power BI

El tablero está en dos formatos con el mismo contenido:

- `Tablero_Reabastecimiento.pbix`: el archivo para abrir directo en Power BI Desktop.
- `Tablero_Reabastecimiento.pbip` con sus carpetas `.SemanticModel` (modelo en TMDL) y `.Report` (reporte en
  PBIR): la versión en texto, que permite revisar en Git cada medida y cada visual.

## Cómo abrirlo

1. Abre `Tablero_Reabastecimiento.pbix` en Power BI Desktop.
2. Si ves datos vacíos o un error de origen, ve a **Transformar datos → Editar parámetros** y cambia
   `RutaDatos` por la ruta de la carpeta `powerbi/datos` en tu equipo.
3. Pulsa **Actualizar**.

Los CSV de `powerbi/datos/` se regeneran con `python src/build_powerbi.py`.

## Páginas

| Página | Qué responde |
|---|---|
| Resumen ejecutivo | Ahorro, capital liberado, días de inventario, rotación y fill rate; inventario semanal y costo por componente de cada política |
| Detalle por producto | Indicadores y ahorro por SKU; inventario semanal frente al punto de reorden del producto elegido |
| Pronóstico | WAPE y sesgo de 2025, método y parámetros por producto, demanda real frente al pronóstico |
| Sensibilidad | Costo y fill rate de ambas políticas con distintas coberturas para la regla actual |

## Modelo

Modelo en estrella con dos dimensiones y tres tablas de hechos:

| Dimensión | Hechos relacionados | Columna |
|---|---|---|
| `dim_producto` | `fact_demanda`, `fact_pronostico`, `fact_simulacion` | `sku` |
| `dim_semana` | `fact_demanda`, `fact_pronostico`, `fact_simulacion` | `semana` |

`sensibilidad` es una tabla aparte con los resultados por escenario.

Las 48 medidas DAX están en la tabla `_Medidas`, ordenadas en carpetas (Base, Costos, Comparación,
Pronóstico, Sensibilidad y Textos). Las principales:

```DAX
Fill rate = DIVIDE ( [Atendido kg], [Demanda kg] )

Inventario USD =
SUMX ( fact_simulacion, fact_simulacion[inventario_final_kg] * RELATED ( dim_producto[costo_usd_kg] ) )

Inventario promedio USD = AVERAGEX ( VALUES ( fact_simulacion[semana] ), [Inventario USD] )

Rotación anual = DIVIDE ( [Costo de lo vendido USD], [Inventario promedio USD] )

Días de inventario = DIVIDE ( 365, [Rotación anual] )

Costo total USD = [Costo mantener USD] + [Costo pedir USD] + [Costo quiebre USD]

Ahorro USD = [Costo total USD actual] - [Costo total USD propuesta]

Capital liberado USD = [Inventario promedio USD actual] - [Inventario promedio USD propuesta]

WAPE 2025 =
DIVIDE (
    SUMX ( fact_pronostico, ABS ( fact_pronostico[demanda_kg] - fact_pronostico[pronostico_kg] ) ),
    [Demanda real kg]
)
```

Las versiones "actual" y "propuesta" de cada indicador filtran `fact_simulacion[politica]` con `CALCULATE`.

## Validación

Los indicadores del tablero coinciden con `data/processed/resumen_politicas.csv` y con los notebooks:
ahorro de USD 76K (−37 %), inventario promedio de USD 892K a USD 428K y fill rate de 99.9 % en ambas
políticas.
