"""Pruebas de las reglas que el modelo nunca debe romper."""
import sys
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

import forecast as fc  # noqa: E402
import simulate  # noqa: E402
from config import DATA_OUT, ORDER_COST  # noqa: E402


@pytest.fixture(scope="module")
def sim():
    path = DATA_OUT / "simulacion_2025.csv"
    if not path.exists():
        pytest.skip("Corre primero src/run_all.py")
    return pd.read_csv(path)


def test_atendido_mas_perdido_es_la_demanda(sim):
    assert np.allclose(sim["atendido_kg"] + sim["perdido_kg"], sim["demanda_kg"])


def test_inventario_nunca_es_negativo(sim):
    assert (sim["inventario_final_kg"] >= 0).all()


def test_ambas_politicas_enfrentan_la_misma_demanda(sim):
    pivot = sim.pivot_table(index=["semana", "sku"], columns="politica", values="demanda_kg")
    assert (pivot["Actual"] == pivot["Propuesta"]).all()


def test_costo_de_pedir_es_numero_de_pedidos_por_costo(sim):
    assert np.allclose(sim["costo_pedir_usd"], sim["pedido_realizado"] * ORDER_COST)


def test_balance_de_inventario_simple():
    # 10 kg iniciales, demanda 6 por semana, se pide 20 kg con lead time 1 en la semana 0
    demand = np.array([6, 6, 6])
    lead_times = np.array([1, 1, 1])
    orders = iter([(20, 1), (0, 0), (0, 0)])
    out = simulate.simulate_sku("X", demand, lead_times, cost=1.0, price=2.0, initial_stock=10,
                                decide_order=lambda t, pos: next(orders))
    assert out["inventario_final_kg"].tolist() == [4, 18, 12]
    assert out["perdido_kg"].sum() == 0


def test_wape_y_sesgo():
    actual = np.array([100, 100])
    forecast = np.array([90, 110])
    assert fc.wape(actual, forecast) == pytest.approx(0.10)
    assert fc.bias(actual, forecast) == pytest.approx(0.0)
