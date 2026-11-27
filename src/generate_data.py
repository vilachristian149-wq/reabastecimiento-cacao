"""Genera la demanda semanal sintética de una exportadora de cacao (2022-2025).

La demanda combina tendencia, estacionalidad anual y ruido. El pico está entre
agosto y octubre, cuando los fabricantes de chocolate se abastecen para las
ventas de fin de año en Europa y Estados Unidos.
"""
import numpy as np
import pandas as pd

from config import DATA_RAW, N_WEEKS, PRODUCTS, SEED, START_WEEK


def build_products() -> pd.DataFrame:
    cols = ["sku", "producto", "precio_usd_kg", "costo_usd_kg", "demanda_base_kg",
            "crecimiento_anual", "amplitud_estacional", "cv_ruido", "lead_time_sem", "lead_time_sd"]
    return pd.DataFrame(PRODUCTS, columns=cols)


def build_demand(products: pd.DataFrame, rng: np.random.Generator) -> pd.DataFrame:
    weeks = pd.date_range(START_WEEK, periods=N_WEEKS, freq="W-MON")
    t = np.arange(N_WEEKS)
    week_of_year = weeks.isocalendar().week.to_numpy().astype(float)
    # pico estacional alrededor de la semana 38 (mediados de septiembre)
    season = np.cos(2 * np.pi * (week_of_year - 38) / 52)

    rows = []
    for p in products.itertuples():
        trend = (1 + p.crecimiento_anual) ** (t / 52)
        mean = p.demanda_base_kg * trend * (1 + p.amplitud_estacional * season)
        noise = rng.normal(0, p.cv_ruido, N_WEEKS)
        demand = np.maximum(0, mean * (1 + noise)).round(0)
        rows.append(pd.DataFrame({"semana": weeks, "sku": p.sku, "demanda_kg": demand}))
    out = pd.concat(rows, ignore_index=True)
    out = out.merge(products[["sku", "precio_usd_kg"]], on="sku")
    out["ventas_usd"] = (out["demanda_kg"] * out["precio_usd_kg"]).round(2)
    return out.drop(columns="precio_usd_kg")


def main() -> None:
    rng = np.random.default_rng(SEED)
    DATA_RAW.mkdir(parents=True, exist_ok=True)
    products = build_products()
    demand = build_demand(products, rng)
    products.to_csv(DATA_RAW / "productos.csv", index=False)
    demand.to_csv(DATA_RAW / "demanda_semanal.csv", index=False)
    print(f"{len(products)} productos y {len(demand):,} filas de demanda en {DATA_RAW}")


if __name__ == "__main__":
    main()
