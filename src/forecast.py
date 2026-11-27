"""Pronóstico de la demanda semanal.

1. Selección: entreno con 2022-2023 y mido el error en 2024 para cada método.
2. Pronóstico: con el mejor método de cada producto, reentreno con 2022-2024
   y pronostico 2025, el año en que se prueba la política de inventarios.

El error de 2024 del método elegido es el que alimenta el stock de seguridad,
porque mide la incertidumbre real del pronóstico y no la de la demanda cruda.
"""
import warnings

import numpy as np
import pandas as pd
from statsmodels.tsa.holtwinters import ExponentialSmoothing, SimpleExpSmoothing

from config import SEASON, SELECTION_TEST_END, SELECTION_TRAIN_END, SIMULATION_START

warnings.filterwarnings("ignore")


def seasonal_naive(train: pd.Series, horizon: int) -> np.ndarray:
    last_season = train.iloc[-SEASON:].to_numpy()
    return np.resize(last_season, horizon)


def moving_average(train: pd.Series, horizon: int, window: int = 8) -> np.ndarray:
    return np.repeat(train.iloc[-window:].mean(), horizon)


def simple_exp_smoothing(train: pd.Series, horizon: int) -> np.ndarray:
    fit = SimpleExpSmoothing(train.to_numpy(), initialization_method="estimated").fit()
    return fit.forecast(horizon)


def holt_winters(train: pd.Series, horizon: int) -> np.ndarray:
    fit = ExponentialSmoothing(train.to_numpy(), trend="add", seasonal="add",
                               seasonal_periods=SEASON, initialization_method="estimated").fit()
    return np.maximum(0, fit.forecast(horizon))


METHODS = {
    "Ingenuo estacional": seasonal_naive,
    "Media móvil 8 semanas": moving_average,
    "Suavizamiento exponencial simple": simple_exp_smoothing,
    "Holt-Winters": holt_winters,
}


def wape(actual: np.ndarray, forecast: np.ndarray) -> float:
    """Error absoluto ponderado: suma de errores / suma de la demanda real."""
    return float(np.abs(actual - forecast).sum() / actual.sum())


def bias(actual: np.ndarray, forecast: np.ndarray) -> float:
    """Sesgo: positivo si el pronóstico se queda corto."""
    return float((actual - forecast).sum() / actual.sum())


def select_methods(demand: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for sku, g in demand.groupby("sku"):
        series = g.set_index("semana")["demanda_kg"]
        train = series[:SELECTION_TRAIN_END]
        test = series[SELECTION_TRAIN_END:SELECTION_TEST_END]
        for name, method in METHODS.items():
            fc = method(train, len(test))
            err = test.to_numpy() - fc
            rows.append({"sku": sku, "metodo": name,
                         "wape": wape(test.to_numpy(), fc),
                         "sesgo": bias(test.to_numpy(), fc),
                         "sigma_error_kg": float(np.std(err, ddof=1))})
    scores = pd.DataFrame(rows)
    scores["elegido"] = scores["wape"] == scores.groupby("sku")["wape"].transform("min")
    return scores


def forecast_simulation_year(demand: pd.DataFrame, scores: pd.DataFrame) -> pd.DataFrame:
    chosen = scores[scores["elegido"]].set_index("sku")["metodo"]
    rows = []
    for sku, g in demand.groupby("sku"):
        series = g.set_index("semana")["demanda_kg"]
        train = series[:SELECTION_TEST_END]
        target = series[SIMULATION_START:]
        fc = METHODS[chosen[sku]](train, len(target))
        rows.append(pd.DataFrame({"semana": target.index, "sku": sku,
                                  "pronostico_kg": np.round(fc, 0),
                                  "demanda_kg": target.to_numpy()}))
    return pd.concat(rows, ignore_index=True)
