"""Corre el caso completo: datos -> SQL -> pronóstico -> política -> simulación -> indicadores."""
import pandas as pd

import build_excel
import build_powerbi
import charts
import database
import forecast as fc
import generate_data
import policy
import simulate
from config import DATA_OUT, DATA_RAW, SELECTION_TEST_END, SENSITIVITY_COVER_WEEKS


def main() -> None:
    generate_data.main()
    products = pd.read_csv(DATA_RAW / "productos.csv")
    demand = pd.read_csv(DATA_RAW / "demanda_semanal.csv", parse_dates=["semana"])

    database.load_table(products, "productos")
    database.load_table(demand, "demanda_semanal")
    abc = database.run_query("01_clasificacion_abc.sql")

    scores = fc.select_methods(demand)
    forecast = fc.forecast_simulation_year(demand, scores)
    params = policy.policy_parameters(products, abc, scores, forecast)
    reorder = policy.reorder_points(forecast, params)

    hist_2024 = demand[(demand["semana"] > "2023-12-31") & (demand["semana"] <= SELECTION_TEST_END)]
    sim = simulate.run(products, params, forecast, reorder, hist_2024)
    database.load_table(sim, "simulacion")

    kpis = database.run_query("02_kpis_politica.sql")
    summary = database.run_query("03_resumen_politica.sql")
    sens = simulate.sensitivity(products, params, forecast, reorder, hist_2024, SENSITIVITY_COVER_WEEKS)

    DATA_OUT.mkdir(parents=True, exist_ok=True)
    for name, df in {"clasificacion_abc": abc, "evaluacion_pronostico": scores, "pronostico_2025": forecast,
                     "parametros_politica": params, "simulacion_2025": sim,
                     "kpis_por_producto": kpis, "resumen_politicas": summary,
                     "sensibilidad_cobertura": sens}.items():
        df.to_csv(DATA_OUT / f"{name}.csv", index=False)

    pd.set_option("display.width", 200)
    print("\nClasificación ABC\n", abc.to_string(index=False))
    print("\nMétodo elegido por producto\n",
          scores[scores["elegido"]][["sku", "metodo", "wape", "sesgo"]].round(3).to_string(index=False))
    print("\nResumen de la cartera en 2025\n", summary.to_string(index=False))
    print("\nSensibilidad a la cobertura de la política actual\n", sens.to_string(index=False))

    charts.main()
    build_excel.main()
    build_powerbi.main()


if __name__ == "__main__":
    main()
