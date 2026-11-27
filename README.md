# Reabastecimiento de inventarios en una exportadora de cacao

> **Caso sintético.** Los datos son simulados y la empresa es ficticia. El caso se basa en mi trabajo de
> bachillerato en Ingeniería Industrial (Universidad de Lima), publicado como póster en el Congreso de
> Ingeniería Industrial 2026: *"Mejora de la gestión de inventarios para incrementar la rotación mediante
> pronóstico de la demanda y políticas de reabastecimiento en una empresa exportadora de cacao"*.

## El problema

Una exportadora de cacao repone sus 8 productos con una regla empírica: revisa el inventario cada 4 semanas
y pide hasta cubrir 10 semanas de la demanda promedio. La regla no mira la estacionalidad, que concentra la
demanda entre agosto y octubre, cuando los fabricantes de chocolate se abastecen para fin de año. Con esa
regla la empresa tiene buen servicio, pero a costa de mucho inventario inmovilizado el resto del año.

## La propuesta

1. **Clasificación ABC** en SQL para definir el nivel de servicio de cada producto (A 98 %, B 95 %, C 90 %).
2. **Pronóstico de la demanda** con cuatro métodos. Para cada producto se elige el de menor error en 2024.
3. **Política de revisión continua** con stock de seguridad, punto de reorden que sigue la estacionalidad
   y lote económico de pedido.
4. **Simulación de 2025** semana a semana. Las dos políticas enfrentan la misma demanda y los mismos lead
   times, así que la diferencia viene solo de cómo se pide.

## Resultados en 2025

| Indicador | Política actual | Política propuesta | Variación |
|---|---:|---:|---:|
| Nivel de servicio (fill rate) | 99.9 % | 99.9 % | igual |
| Inventario promedio | USD 892K | USD 428K | **−52 %** |
| Rotación anual | 10.4 veces | 21.7 veces | **×2.1** |
| Días de inventario | 35 | 17 | **−18 días** |
| Costo total de la política | USD 207K | USD 131K | **−37 %** |

Con el mismo nivel de servicio, la propuesta reduce el inventario a la mitad. Pide más seguido (172 pedidos
frente a 104), pero el ahorro en costo de mantener inventario compensa con creces el costo de emitirlos.

![Pronóstico frente a la demanda real](outputs/charts/01_pronostico.png)

![Inventario semanal por política](outputs/charts/02_inventario.png)

### ¿Depende del supuesto de la política actual?

No. El resultado se repite con otras coberturas para la regla actual. Con poca cobertura la empresa sufre
quiebres en temporada alta, y con mucha acumula inventario. La política propuesta tiene el menor costo en
todos los casos.

| Cobertura de la regla actual | Fill rate actual | Días de inventario actual | Costo actual | Costo propuesta |
|---:|---:|---:|---:|---:|
| 6 semanas | 90.7 % | 15 | USD 349K | USD 131K |
| 8 semanas | 98.4 % | 24 | USD 201K | USD 131K |
| 10 semanas (caso base) | 99.9 % | 35 | USD 207K | USD 131K |
| 12 semanas | 100.0 % | 48 | USD 268K | USD 131K |

![Sensibilidad](outputs/charts/03_sensibilidad.png)

![Costos por componente](outputs/charts/04_costos.png)

### Lo que no mejora

En el grano orgánico, la propuesta baja el fill rate de 100 % a 99.6 %. Su pronóstico usa el método ingenuo
estacional, que subestima la demanda en 9 % porque no capta el crecimiento del producto. Es el primer
candidato para mejorar el pronóstico.

## Parámetros por producto

| SKU | Producto | Clase | Método elegido | WAPE 2024 | Stock de seguridad | Lote económico |
|---|---|:---:|---|---:|---:|---:|
| GRN-CONV | Grano de cacao convencional | A | Holt-Winters | 18.9 % | 25.9 t | 31.3 t |
| GRN-ORG | Grano de cacao orgánico | A | Ingenuo estacional | 22.8 % | 18.1 t | 20.5 t |
| GRN-FINO | Grano de cacao fino de aroma | A | Holt-Winters | 27.3 % | 8.1 t | 10.3 t |
| NIBS | Nibs de cacao | A | Media móvil 8 semanas | 26.4 % | 2.6 t | 6.8 t |
| POLVO | Cacao en polvo | A | Holt-Winters | 18.7 % | 3.2 t | 9.0 t |
| MANTECA | Manteca de cacao | B | Holt-Winters | 29.2 % | 1.9 t | 4.7 t |
| LICOR | Licor de cacao | B | Media móvil 8 semanas | 22.0 % | 2.6 t | 7.1 t |
| COB70 | Cobertura de chocolate 70 % | C | Holt-Winters | 35.9 % | 1.2 t | 5.0 t |

## Tablero de Power BI

Cuatro páginas sobre un modelo en estrella con 48 medidas DAX: resumen ejecutivo, detalle por producto,
pronóstico y sensibilidad. Se abre con [`powerbi/Tablero_Reabastecimiento.pbix`](powerbi/Tablero_Reabastecimiento.pbix)
y la [guía](powerbi/GUIA_POWERBI.md) explica el modelo y cómo apuntarlo a los datos.

![Resumen ejecutivo](outputs/powerbi/01_resumen.jpg)

<table>
<tr>
<td><img src="outputs/powerbi/02_producto.jpg" alt="Detalle por producto"></td>
<td><img src="outputs/powerbi/03_pronostico.jpg" alt="Pronóstico"></td>
</tr>
<tr>
<td colspan="2"><img src="outputs/powerbi/04_sensibilidad.jpg" alt="Sensibilidad" width="50%"></td>
</tr>
</table>

## Notebooks

| Notebook | Contenido |
|---|---|
| [01_exploracion_sql](notebooks/01_exploracion_sql.ipynb) | Exploración en SQL, estacionalidad, clasificación ABC y validación SQL frente a pandas |
| [02_pronostico](notebooks/02_pronostico.ipynb) | Comparación de cuatro métodos, WAPE y sesgo, pronóstico de 2025 |
| [03_politica_simulacion](notebooks/03_politica_simulacion.ipynb) | Stock de seguridad, punto de reorden, lote económico, simulación y sensibilidad |

## Cómo se calcula

- **Stock de seguridad**, con demanda y lead time inciertos: `SS = z × √(LT × σ² + d² × σLT²)`. Se usa el
  error del pronóstico (σ) y no la variabilidad de la demanda, porque lo que la política debe cubrir es lo
  que el pronóstico no anticipa.
- **Punto de reorden semanal**: demanda pronosticada durante el lead time más el stock de seguridad. Sube
  antes de la temporada alta y baja después.
- **Lote económico**: `EOQ = √(2 × D × S / H)`, con costo por pedido de USD 250 y costo de mantener de 20 %
  anual sobre el costo unitario.
- **Costo de quiebre**: margen perdido de la venta no atendida.

## Herramientas

| Herramienta | Uso en el proyecto |
|---|---|
| **SQL (SQLite)** | Clasificación ABC con funciones de ventana e indicadores de cada política (`sql/`) |
| **Python** | Datos sintéticos, pronóstico con `statsmodels`, política y simulación (`src/`) |
| **Excel** | Modelo con fórmulas vivas: cambiar un supuesto recalcula la política (`excel/`) |
| **Power BI** | Tablero de cuatro páginas con modelo en estrella y 48 medidas DAX (`powerbi/`) |
| **Jupyter** | Tres notebooks que recorren el análisis paso a paso (`notebooks/`) |
| **pytest** | Pruebas de balance de inventario y consistencia de la simulación (`tests/`) |

Los indicadores se calculan dos veces, en SQL y en pandas, y coinciden. El stock de seguridad y el lote
económico del Excel coinciden con los de Python.

## Estructura

```
├── data/
│   ├── raw/           demanda semanal sintética y maestro de productos
│   └── processed/     pronóstico, parámetros, simulación e indicadores
├── notebooks/         01 SQL y ABC, 02 pronóstico, 03 política y simulación
├── sql/               consultas de clasificación ABC e indicadores
├── src/               pipeline en Python
├── excel/             modelo con fórmulas
├── powerbi/           tablero (.pbix y .pbip), datos en estrella y guía
├── outputs/           gráficos y capturas del tablero
└── tests/             pruebas
```

## Cómo reproducirlo

```bash
pip install -r requirements.txt
python src/run_all.py
python -m pytest
```

Todo el caso se regenera con la semilla fija de `src/config.py`, donde también están los supuestos.

## Autor

**Christian Vila Ramos** · Bachiller en Ingeniería Industrial, Universidad de Lima ·
[LinkedIn](https://www.linkedin.com/in/christianvilaramos/)
