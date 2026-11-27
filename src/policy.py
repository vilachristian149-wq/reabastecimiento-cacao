"""Parámetros de la política propuesta: stock de seguridad, punto de reorden y lote económico.

Stock de seguridad con demanda y lead time inciertos:
    SS = z * sqrt(LT * sigma_error^2 + d^2 * sigma_LT^2)
Punto de reorden semanal (sigue la estacionalidad del pronóstico):
    s_t = demanda pronosticada durante el lead time + SS
Lote económico de pedido:
    EOQ = sqrt(2 * D * S / H)
"""
import numpy as np
import pandas as pd
from scipy.stats import norm

from config import HOLDING_RATE, ORDER_COST, SERVICE_LEVEL


def policy_parameters(products: pd.DataFrame, abc: pd.DataFrame, scores: pd.DataFrame,
                      forecast: pd.DataFrame) -> pd.DataFrame:
    chosen = scores[scores["elegido"]][["sku", "metodo", "wape", "sigma_error_kg"]]
    fc = forecast.groupby("sku")["pronostico_kg"].agg(demanda_semanal_kg="mean", demanda_anual_kg="sum")
    df = (products.merge(abc[["sku", "clase"]], on="sku")
                  .merge(chosen, on="sku")
                  .merge(fc, left_on="sku", right_index=True))
    df["nivel_servicio"] = df["clase"].map(SERVICE_LEVEL)
    df["z"] = norm.ppf(df["nivel_servicio"])
    df["stock_seguridad_kg"] = df["z"] * np.sqrt(
        df["lead_time_sem"] * df["sigma_error_kg"] ** 2
        + df["demanda_semanal_kg"] ** 2 * df["lead_time_sd"] ** 2)
    df["costo_mantener_anual_usd_kg"] = df["costo_usd_kg"] * HOLDING_RATE
    df["lote_economico_kg"] = np.sqrt(2 * df["demanda_anual_kg"] * ORDER_COST
                                      / df["costo_mantener_anual_usd_kg"])
    df["lote_economico_kg"] = (df["lote_economico_kg"] / 100).round() * 100
    df["pedidos_al_ano"] = df["demanda_anual_kg"] / df["lote_economico_kg"]
    return df.round({"stock_seguridad_kg": 0, "z": 3, "demanda_semanal_kg": 0})


def reorder_points(forecast: pd.DataFrame, params: pd.DataFrame) -> pd.DataFrame:
    """Punto de reorden semana a semana: demanda esperada durante el lead time + SS."""
    rows = []
    for p in params.itertuples():
        fc = forecast[forecast["sku"] == p.sku]["pronostico_kg"].to_numpy()
        lt = int(round(p.lead_time_sem))
        padded = np.concatenate([fc, np.repeat(fc[-1], lt)])
        demand_lt = np.array([padded[t:t + lt].sum() for t in range(len(fc))])
        rows.append(pd.DataFrame({
            "semana": forecast[forecast["sku"] == p.sku]["semana"].to_numpy(),
            "sku": p.sku,
            "punto_reorden_kg": np.round(demand_lt + p.stock_seguridad_kg, 0),
        }))
    return pd.concat(rows, ignore_index=True)
