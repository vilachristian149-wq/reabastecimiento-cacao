"""Gráficos del caso para el README y la página del portafolio."""
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from config import CHARTS, DATA_OUT

ACTUAL = "#8c96a3"
PROPUESTA = "#1f5f8b"
ACCENT = "#d98c2b"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 10, "axes.spines.top": False,
    "axes.spines.right": False, "axes.titleweight": "bold", "axes.titlesize": 12,
    "axes.titlelocation": "left", "figure.dpi": 150,
})


def save(fig, name):
    CHARTS.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(CHARTS / name, bbox_inches="tight")
    plt.close(fig)


def forecast_vs_actual(forecast, sku="GRN-CONV"):
    d = forecast[forecast["sku"] == sku]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    ax.plot(d["semana"], d["demanda_kg"] / 1000, color=ACTUAL, lw=1.2, label="Demanda real")
    ax.plot(d["semana"], d["pronostico_kg"] / 1000, color=PROPUESTA, lw=2, label="Pronóstico Holt-Winters")
    ax.set_title(f"Pronóstico frente a la demanda real de 2025 · {sku}")
    ax.set_ylabel("Toneladas por semana")
    ax.legend(frameon=False, loc="upper left")
    save(fig, "01_pronostico.png")


def inventory_trajectory(sim, sku="GRN-CONV"):
    d = sim[sim["sku"] == sku]
    fig, ax = plt.subplots(figsize=(9, 3.6))
    for name, color in [("Actual", ACTUAL), ("Propuesta", PROPUESTA)]:
        g = d[d["politica"] == name]
        ax.plot(g["semana"], g["inventario_final_kg"] / 1000, color=color, lw=2, label=f"Política {name.lower()}")
    ax.set_title(f"Inventario físico al cierre de cada semana en 2025 · {sku}")
    ax.set_ylabel("Toneladas")
    ax.legend(frameon=False, loc="upper right", ncol=2)
    save(fig, "02_inventario.png")


def sensitivity_frontier(sens):
    actual = sens[sens["politica"] == "Actual"]
    prop = sens[sens["politica"] == "Propuesta"].iloc[0]
    fig, ax = plt.subplots(figsize=(7.5, 4.5))
    ax.plot(actual["dias_inventario"], actual["fill_rate"] * 100, color=ACTUAL, marker="o", lw=1.5,
            label="Política actual con distintas coberturas")
    for r in actual.itertuples():
        ax.annotate(f"{r.cobertura_actual_semanas} sem.\nUSD {r.costo_total_usd/1000:,.0f}K",
                    (r.dias_inventario, r.fill_rate * 100), textcoords="offset points",
                    xytext=(8, 4) if r.fill_rate < 0.95 else (8, -18),
                    fontsize=8, color="#4a5563")
    ax.scatter(prop["dias_inventario"], prop["fill_rate"] * 100, color=PROPUESTA, s=90, zorder=3,
               label="Política propuesta")
    ax.annotate(f"Propuesta\nUSD {prop['costo_total_usd']/1000:,.0f}K", (prop["dias_inventario"], prop["fill_rate"] * 100),
                textcoords="offset points", xytext=(-70, -30), fontsize=9, color=PROPUESTA, weight="bold")
    ax.set_xlabel("Días de inventario")
    ax.set_ylabel("Nivel de servicio (fill rate, %)")
    ax.set_title("Más inventario no compra más servicio")
    ax.legend(frameon=False, loc="lower right")
    save(fig, "03_sensibilidad.png")


def cost_breakdown(summary):
    parts = [("costo_mantener_usd", "Mantener inventario", PROPUESTA),
             ("costo_pedir_usd", "Emitir pedidos", ACCENT),
             ("costo_quiebre_usd", "Margen perdido por quiebres", "#b5473a")]
    fig, ax = plt.subplots(figsize=(7.5, 3.4))
    left = pd.Series(0.0, index=summary.index)
    for col, label, color in parts:
        ax.barh(summary["politica"], summary[col] / 1000, left=left / 1000, color=color, label=label)
        left += summary[col]
    for i, total in enumerate(summary["costo_total_usd"]):
        ax.text(total / 1000 + 3, i, f"USD {total/1000:,.0f}K", va="center", fontsize=9)
    ax.set_xlabel("Miles de USD en 2025")
    ax.set_title("Costo total de la política de inventarios")
    ax.set_xlim(0, summary["costo_total_usd"].max() / 1000 * 1.18)
    ax.legend(frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.22), ncol=3, fontsize=8)
    save(fig, "04_costos.png")


def main():
    forecast = pd.read_csv(DATA_OUT / "pronostico_2025.csv", parse_dates=["semana"])
    sim = pd.read_csv(DATA_OUT / "simulacion_2025.csv", parse_dates=["semana"])
    sens = pd.read_csv(DATA_OUT / "sensibilidad_cobertura.csv")
    summary = pd.read_csv(DATA_OUT / "resumen_politicas.csv")
    forecast_vs_actual(forecast)
    inventory_trajectory(sim)
    sensitivity_frontier(sens)
    cost_breakdown(summary)
    print(f"Gráficos en {CHARTS}")


if __name__ == "__main__":
    main()
