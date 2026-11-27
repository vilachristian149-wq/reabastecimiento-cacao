"""Simula 2025 semana a semana con la política actual y con la propuesta.

Las dos políticas enfrentan la misma demanda real y los mismos tiempos de
entrega, así que la diferencia en los resultados se debe solo a cómo se pide.

Cada semana: llegan los pedidos que vencen, se atiende la demanda (lo que no
hay se pierde) y se revisa si corresponde pedir.
"""
import numpy as np
import pandas as pd

from config import CURRENT_COVER_WEEKS, CURRENT_REVIEW_WEEKS, HOLDING_RATE, ORDER_COST, SEED


def lead_time_draws(products: pd.DataFrame, n_weeks: int) -> dict:
    """Un lead time por semana y producto, compartido por ambas políticas."""
    rng = np.random.default_rng(SEED + 1)
    return {p.sku: np.maximum(1, np.round(rng.normal(p.lead_time_sem, p.lead_time_sd, n_weeks))).astype(int)
            for p in products.itertuples()}


def simulate_sku(sku, demand, lead_times, cost, price, initial_stock, decide_order) -> pd.DataFrame:
    n = len(demand)
    on_hand = initial_stock
    arrivals = np.zeros(n + 20)
    rows = []
    for t in range(n):
        on_hand += arrivals[t]
        served = min(on_hand, demand[t])
        lost = demand[t] - served
        on_hand -= served
        position = on_hand + arrivals[t + 1:].sum()
        qty, n_orders = decide_order(t, position)
        if qty > 0:
            arrivals[t + lead_times[t]] += qty
        rows.append({
            "sku": sku, "t": t, "demanda_kg": demand[t], "atendido_kg": served, "perdido_kg": lost,
            "inventario_final_kg": on_hand, "pedido_kg": qty, "pedido_realizado": n_orders,
            "costo_mantener_usd": on_hand * cost * HOLDING_RATE / 52,
            "costo_pedir_usd": n_orders * ORDER_COST,
            "costo_quiebre_usd": lost * (price - cost),
        })
    return pd.DataFrame(rows)


def run(products, params, forecast, reorder, demand_hist, cover_weeks=CURRENT_COVER_WEEKS) -> pd.DataFrame:
    weeks = sorted(forecast["semana"].unique())
    draws = lead_time_draws(products, len(weeks))
    hist_avg = demand_hist.groupby("sku")["demanda_kg"].mean()
    results = []
    for p in params.itertuples():
        demand = forecast[forecast["sku"] == p.sku]["demanda_kg"].to_numpy()
        rop = reorder[reorder["sku"] == p.sku]["punto_reorden_kg"].to_numpy()
        initial = 4 * hist_avg[p.sku]  # ambas políticas parten con 4 semanas de inventario

        def current(t, position, up_to=cover_weeks * hist_avg[p.sku]):
            if t % CURRENT_REVIEW_WEEKS == 0 and position < up_to:
                return up_to - position, 1
            return 0, 0

        def proposed(t, position, q=p.lote_economico_kg):
            n_orders = 0
            while position + n_orders * q <= rop[t]:
                n_orders += 1
            return n_orders * q, n_orders

        for name, rule in [("Actual", current), ("Propuesta", proposed)]:
            sim = simulate_sku(p.sku, demand, draws[p.sku], p.costo_usd_kg, p.precio_usd_kg, initial, rule)
            sim["politica"] = name
            sim["semana"] = [weeks[i] for i in sim["t"]]
            results.append(sim)
    out = pd.concat(results, ignore_index=True).drop(columns="t")
    return out.merge(reorder, on=["semana", "sku"], how="left")


def portfolio_summary(sim: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """Indicadores de la cartera por política, calculados en pandas para la sensibilidad."""
    df = sim.merge(products[["sku", "costo_usd_kg"]], on="sku")
    rows = []
    for name, g in df.groupby("politica"):
        inventory = (g["inventario_final_kg"] * g["costo_usd_kg"]).groupby(g["semana"]).sum().mean()
        cogs = (g["atendido_kg"] * g["costo_usd_kg"]).sum()
        rows.append({"politica": name,
                     "fill_rate": g["atendido_kg"].sum() / g["demanda_kg"].sum(),
                     "inventario_promedio_usd": inventory,
                     "dias_inventario": 365 * inventory / cogs,
                     "costo_total_usd": (g["costo_mantener_usd"] + g["costo_pedir_usd"]
                                         + g["costo_quiebre_usd"]).sum()})
    return pd.DataFrame(rows)


def sensitivity(products, params, forecast, reorder, demand_hist, covers) -> pd.DataFrame:
    """Repite la simulación con distintas coberturas para la política actual."""
    rows = []
    for cover in covers:
        summary = portfolio_summary(run(products, params, forecast, reorder, demand_hist, cover), products)
        rows.append(summary.assign(cobertura_actual_semanas=cover))
    out = pd.concat(rows, ignore_index=True)
    return out[["cobertura_actual_semanas", "politica", "fill_rate", "inventario_promedio_usd",
                "dias_inventario", "costo_total_usd"]].round(
        {"fill_rate": 4, "inventario_promedio_usd": 0, "dias_inventario": 1, "costo_total_usd": 0})
