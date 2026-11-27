"""Arma el modelo en Excel con fórmulas vivas, para que la política se pueda auditar y cambiar."""
import pandas as pd
from openpyxl import Workbook
from openpyxl.styles import Alignment, Border, Font, PatternFill, Side
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation

from config import DATA_OUT, EXCEL_DIR, HOLDING_RATE, ORDER_COST, SERVICE_LEVEL

BLUE = "1F5F8B"
INPUT_FILL = PatternFill("solid", fgColor="FFF4E0")    # celdas que el usuario puede cambiar
HEADER_FILL = PatternFill("solid", fgColor=BLUE)
THIN = Side(style="thin", color="D0D5DB")
BORDER = Border(top=THIN, bottom=THIN, left=THIN, right=THIN)


def header(ws, row, labels):
    for col, label in enumerate(labels, start=1):
        c = ws.cell(row=row, column=col, value=label)
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HEADER_FILL
        c.alignment = Alignment(wrap_text=True, vertical="center", horizontal="center")
        c.border = BORDER
    ws.row_dimensions[row].height = 32


def widths(ws, values):
    for i, w in enumerate(values, start=1):
        ws.column_dimensions[get_column_letter(i)].width = w


def sheet_assumptions(wb):
    ws = wb.active
    ws.title = "Supuestos"
    ws["A1"] = "Supuestos de la política de inventarios"
    ws["A1"].font = Font(bold=True, size=14, color=BLUE)
    ws["A2"] = "Las celdas en color crema se pueden cambiar; el resto del modelo se recalcula."
    rows = [("Costo anual de mantener inventario (% del costo)", HOLDING_RATE, "0%"),
            ("Costo por pedido (USD)", ORDER_COST, "#,##0")]
    for i, (label, value, fmt) in enumerate(rows, start=4):
        ws.cell(row=i, column=1, value=label)
        c = ws.cell(row=i, column=2, value=value)
        c.number_format = fmt
        c.fill = INPUT_FILL
    ws["A7"] = "Nivel de servicio por clase ABC"
    ws["A7"].font = Font(bold=True)
    header(ws, 8, ["Clase", "Nivel de servicio"])
    for i, (cls, level) in enumerate(SERVICE_LEVEL.items(), start=9):
        ws.cell(row=i, column=1, value=cls)
        c = ws.cell(row=i, column=2, value=level)
        c.number_format = "0.0%"
        c.fill = INPUT_FILL
    widths(ws, [48, 18])
    return {"holding": "Supuestos!$B$4", "order": "Supuestos!$B$5", "levels": "Supuestos!$A$9:$B$11"}


def sheet_policy(wb, params, refs):
    ws = wb.create_sheet("Politica")
    ws["A1"] = "Parámetros de la política propuesta por producto"
    ws["A1"].font = Font(bold=True, size=14, color=BLUE)
    ws["A2"] = ("Datos del pronóstico en crema; fórmulas en blanco. "
                "SS = z × √(LT × σ² + d² × σLT²) · Punto de reorden = d × LT + SS · EOQ = √(2DS/H)")
    labels = ["SKU", "Producto", "Clase", "Costo USD/kg", "Demanda semanal (kg)", "σ error pronóstico (kg)",
              "Lead time (sem.)", "σ lead time (sem.)", "Nivel de servicio", "z", "Stock de seguridad (kg)",
              "Punto de reorden promedio (kg)", "Demanda anual (kg)", "Costo mantener USD/kg/año",
              "Lote económico EOQ (kg)", "Pedidos al año", "Costo anual de la política (USD)"]
    header(ws, 4, labels)
    first = 5
    for i, p in enumerate(params.itertuples(), start=first):
        values = [p.sku, p.producto, p.clase, p.costo_usd_kg, p.demanda_semanal_kg, round(p.sigma_error_kg, 0),
                  p.lead_time_sem, p.lead_time_sd]
        for col, v in enumerate(values, start=1):
            c = ws.cell(row=i, column=col, value=v)
            if col >= 4:
                c.fill = INPUT_FILL
        r = i
        formulas = {
            9: f"=VLOOKUP(C{r},{refs['levels']},2,FALSE)",
            10: f"=NORM.S.INV(I{r})",
            11: f"=J{r}*SQRT(G{r}*F{r}^2+E{r}^2*H{r}^2)",
            12: f"=E{r}*G{r}+K{r}",
            13: f"=E{r}*52",
            14: f"=D{r}*{refs['holding']}",
            15: f"=MROUND(SQRT(2*M{r}*{refs['order']}/N{r}),100)",
            16: f"=M{r}/O{r}",
            17: f"=N{r}*(O{r}/2+K{r})+{refs['order']}*M{r}/O{r}",
        }
        for col, f in formulas.items():
            ws.cell(row=r, column=col, value=f)
        for col in range(1, len(labels) + 1):
            ws.cell(row=r, column=col).border = BORDER
    last = first + len(params) - 1
    total = last + 1
    ws.cell(row=total, column=1, value="Total").font = Font(bold=True)
    ws.cell(row=total, column=17, value=f"=SUM(Q{first}:Q{last})").font = Font(bold=True)

    fmt = {4: "0.00", 5: "#,##0", 6: "#,##0", 7: "0", 8: "0.0", 9: "0.0%", 10: "0.000", 11: "#,##0",
           12: "#,##0", 13: "#,##0", 14: "0.00", 15: "#,##0", 16: "0.0", 17: "#,##0"}
    for col, f in fmt.items():
        for r in range(first, total + 1):
            ws.cell(row=r, column=col).number_format = f

    dv = DataValidation(type="list", formula1='"A,B,C"', allow_blank=False)
    ws.add_data_validation(dv)
    dv.add(f"C{first}:C{last}")
    ws.freeze_panes = "C5"
    widths(ws, [11, 30, 7, 10, 12, 12, 9, 9, 10, 8, 12, 13, 13, 12, 12, 9, 14])


def sheet_results(wb, summary, sens):
    ws = wb.create_sheet("Resultados")
    ws["A1"] = "Resultados de la simulación de 2025"
    ws["A1"].font = Font(bold=True, size=14, color=BLUE)
    ws["A2"] = "Valores calculados en Python con la misma demanda y los mismos lead times para ambas políticas."
    labels = ["Política", "Fill rate", "Semanas-producto con quiebre", "Inventario promedio (USD)",
              "Rotación anual", "Días de inventario", "Pedidos", "Costo mantener (USD)",
              "Costo pedir (USD)", "Margen perdido (USD)", "Costo total (USD)"]
    header(ws, 4, labels)
    cols = ["politica", "fill_rate", "semanas_producto_con_quiebre", "inventario_promedio_usd", "rotacion_anual",
            "dias_inventario", "pedidos", "costo_mantener_usd", "costo_pedir_usd", "costo_quiebre_usd",
            "costo_total_usd"]
    fmts = [None, "0.0%", "0", "#,##0", "0.0", "0.0", "0", "#,##0", "#,##0", "#,##0", "#,##0"]
    for i, row in enumerate(summary[cols].itertuples(index=False), start=5):
        for j, v in enumerate(row, start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.border = BORDER
            if fmts[j - 1]:
                c.number_format = fmts[j - 1]
    ws["A8"] = "Variación de la propuesta frente a la actual"
    ws["A8"].font = Font(bold=True)
    for j, label in [(4, "Inventario"), (6, "Días"), (11, "Costo total")]:
        col = get_column_letter(j)
        ws.cell(row=9, column=j - 1 if j > 4 else 3, value=label)
        c = ws.cell(row=9, column=j, value=f"={col}6/{col}5-1")
        c.number_format = "+0%;-0%"

    ws["A12"] = "Sensibilidad: política actual con distintas coberturas"
    ws["A12"].font = Font(bold=True)
    header(ws, 13, ["Cobertura actual (semanas)", "Política", "Fill rate", "Inventario promedio (USD)",
                    "Días de inventario", "Costo total (USD)"])
    for i, row in enumerate(sens.itertuples(index=False), start=14):
        for j, (v, f) in enumerate(zip(row, [None, None, "0.0%", "#,##0", "0.0", "#,##0"]), start=1):
            c = ws.cell(row=i, column=j, value=v)
            c.border = BORDER
            if f:
                c.number_format = f
    widths(ws, [14, 12, 12, 16, 12, 12, 10, 14, 12, 14, 14])


def sheet_data(wb, sim):
    ws = wb.create_sheet("Simulacion")
    cols = ["semana", "sku", "politica", "demanda_kg", "atendido_kg", "perdido_kg", "inventario_final_kg",
            "pedido_kg", "costo_mantener_usd", "costo_pedir_usd", "costo_quiebre_usd"]
    header(ws, 1, cols)
    for i, row in enumerate(sim[cols].itertuples(index=False), start=2):
        for j, v in enumerate(row, start=1):
            ws.cell(row=i, column=j, value=v)
    ws.auto_filter.ref = f"A1:{get_column_letter(len(cols))}{len(sim) + 1}"
    ws.freeze_panes = "A2"
    widths(ws, [12, 11, 11] + [13] * 8)


def main():
    params = pd.read_csv(DATA_OUT / "parametros_politica.csv")
    summary = pd.read_csv(DATA_OUT / "resumen_politicas.csv")
    sens = pd.read_csv(DATA_OUT / "sensibilidad_cobertura.csv")
    sim = pd.read_csv(DATA_OUT / "simulacion_2025.csv")
    sim["semana"] = pd.to_datetime(sim["semana"]).dt.date

    wb = Workbook()
    refs = sheet_assumptions(wb)
    sheet_policy(wb, params, refs)
    sheet_results(wb, summary, sens)
    sheet_data(wb, sim)
    wb.calculation.fullCalcOnLoad = True
    EXCEL_DIR.mkdir(parents=True, exist_ok=True)
    path = EXCEL_DIR / "modelo_reabastecimiento.xlsx"
    wb.save(path)
    print(f"Modelo en {path}")


if __name__ == "__main__":
    main()
