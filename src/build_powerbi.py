"""Exporta un modelo en estrella listo para importar en Power BI."""
import pandas as pd

from config import DATA_OUT, DATA_RAW, POWERBI_DIR


def main():
    out = POWERBI_DIR / "datos"
    out.mkdir(parents=True, exist_ok=True)
    products = pd.read_csv(DATA_RAW / "productos.csv")
    abc = pd.read_csv(DATA_OUT / "clasificacion_abc.csv")
    params = pd.read_csv(DATA_OUT / "parametros_politica.csv")
    demand = pd.read_csv(DATA_RAW / "demanda_semanal.csv", parse_dates=["semana"])
    forecast = pd.read_csv(DATA_OUT / "pronostico_2025.csv", parse_dates=["semana"])
    sim = pd.read_csv(DATA_OUT / "simulacion_2025.csv", parse_dates=["semana"])

    dim_product = (products[["sku", "producto", "precio_usd_kg", "costo_usd_kg", "lead_time_sem"]]
                   .merge(abc[["sku", "clase"]], on="sku")
                   .merge(params[["sku", "metodo", "wape", "stock_seguridad_kg", "lote_economico_kg"]], on="sku"))

    weeks = pd.DataFrame({"semana": sorted(demand["semana"].unique())})
    weeks["anio"] = weeks["semana"].dt.year
    weeks["mes"] = weeks["semana"].dt.month
    weeks["trimestre"] = "T" + weeks["semana"].dt.quarter.astype(str)
    weeks["semana_iso"] = weeks["semana"].dt.isocalendar().week.astype(int)
    weeks["temporada"] = weeks["mes"].map(lambda m: "Alta" if m in (8, 9, 10) else "Regular")

    fact_sim = sim.drop(columns=["punto_reorden_kg"]).merge(
        sim[sim["politica"] == "Propuesta"][["semana", "sku", "punto_reorden_kg"]], on=["semana", "sku"], how="left")

    sens = pd.read_csv(DATA_OUT / "sensibilidad_cobertura.csv")
    sens.insert(1, "cobertura", sens["cobertura_actual_semanas"].astype(str) + " semanas")

    sens.to_csv(out / "sensibilidad.csv", index=False)
    dim_product.to_csv(out / "dim_producto.csv", index=False)
    weeks.to_csv(out / "dim_semana.csv", index=False)
    demand.to_csv(out / "fact_demanda.csv", index=False)
    forecast.to_csv(out / "fact_pronostico.csv", index=False)
    fact_sim.to_csv(out / "fact_simulacion.csv", index=False)
    print(f"Modelo de Power BI en {out}")


if __name__ == "__main__":
    main()
