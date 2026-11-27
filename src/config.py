"""Supuestos del caso. Todo el proyecto lee de aquí, para que cambiar un supuesto sea cambiar una línea."""
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA_RAW = ROOT / "data" / "raw"
DATA_OUT = ROOT / "data" / "processed"
DB_PATH = ROOT / "data" / "cacao.db"
CHARTS = ROOT / "outputs" / "charts"
EXCEL_DIR = ROOT / "excel"
POWERBI_DIR = ROOT / "powerbi"

SEED = 42
START_WEEK = "2022-01-03"          # primer lunes de 2022
N_WEEKS = 209                      # 2022-2025: del 03-01-2022 al 29-12-2025, cuatro años de demanda semanal
SEASON = 52

# Ventanas de trabajo: elegir el método en 2024 y probar la política en 2025.
SELECTION_TRAIN_END = "2023-12-31"
SELECTION_TEST_END = "2024-12-31"
SIMULATION_START = "2025-01-01"

# Costos de la política de inventarios
HOLDING_RATE = 0.20                # costo anual de mantener inventario, % del costo unitario
ORDER_COST = 250.0                 # USD por pedido (gestión, transporte local, inspección)
SERVICE_LEVEL = {"A": 0.98, "B": 0.95, "C": 0.90}

# Política actual de la empresa (regla empírica): revisa cada 4 semanas
# y pide hasta cubrir 10 semanas de la demanda promedio de 2024, sin mirar la estacionalidad.
# El caso base usa 10 semanas porque logra el mismo nivel de servicio que la propuesta;
# la sensibilidad prueba otras coberturas.
CURRENT_REVIEW_WEEKS = 4
CURRENT_COVER_WEEKS = 10
SENSITIVITY_COVER_WEEKS = [6, 8, 10, 12]

# Productos: precio y costo en USD/kg, demanda base en kg/semana,
# crecimiento anual, amplitud estacional, ruido (CV) y lead time en semanas.
PRODUCTS = [
    # sku,        nombre,                          precio, costo, demanda, crec, amp,  cv,   lt, lt_sd
    ("GRN-CONV", "Grano de cacao convencional",      3.2,  2.6, 18000, 0.04, 0.25, 0.18, 3, 0.5),
    ("GRN-ORG",  "Grano de cacao orgánico",          4.5,  3.6,  9000, 0.10, 0.25, 0.22, 3, 0.6),
    ("GRN-FINO", "Grano de cacao fino de aroma",     6.0,  4.6,  3000, 0.08, 0.30, 0.30, 4, 0.8),
    ("NIBS",     "Nibs de cacao",                    8.5,  6.2,  1500, 0.12, 0.20, 0.25, 2, 0.4),
    ("POLVO",    "Cacao en polvo",                   7.0,  5.0,  2500, 0.05, 0.15, 0.20, 2, 0.4),
    ("MANTECA",  "Manteca de cacao",                11.0,  8.4,  1200, 0.06, 0.20, 0.28, 3, 0.5),
    ("LICOR",    "Licor de cacao",                   7.8,  5.9,  2000, 0.03, 0.20, 0.24, 3, 0.5),
    ("COB70",    "Cobertura de chocolate 70 %",      9.5,  6.8,   800, 0.15, 0.35, 0.35, 2, 0.5),
]
