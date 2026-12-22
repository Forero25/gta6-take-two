"""El armado de resultados/estudio_eventos.json, con precios y estudios sintéticos (sin descargar nada)."""
import os, sys

import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from correr import armar, guardar  # noqa: E402

FECHAS = pd.bdate_range("2026-01-05", periods=10)
PRECIOS = pd.DataFrame({"TTWO": np.arange(100.0, 110.0), "QQQ": 500.0, "ESPO": 80.0, "RBLX": 60.0}, index=FECHAS)
EVENTOS = [
    {"id": "trailer", "tipo": "anuncio", "confundido": False},
    {"id": "retraso", "tipo": "retraso", "confundido": False},
    {"id": "retraso_con_resultados", "tipo": "retraso", "confundido": True},
    {"id": "futuro", "tipo": "anuncio", "confundido": False},
]


def est(dia0, raa, sigma=0.02):
    return {"dia0_efectivo": str(dia0.date()), "sigma": sigma, "0_1": {"raa": raa}}


BASE = {"trailer": est(FECHAS[3], 0.05, 0.01), "retraso": est(FECHAS[6], -0.10, 0.03),
        "retraso_con_resultados": est(FECHAS[8], -0.30, 0.02), "futuro": None}
OTROS = {k: None for k in BASE}


def test_valor_en_dolares_usa_el_cierre_previo_y_las_acciones_conocidas_al_dia_0():
    # Las acciones cambian el día 6: el evento de ese día ya las ve; el del día 3 ve las anteriores.
    acciones = pd.Series([1e6, 2e6], index=pd.DatetimeIndex([FECHAS[0], FECHAS[6]], tz="America/New_York"))
    s = armar(PRECIOS, acciones, BASE, OTROS, OTROS, EVENTOS)
    ev = {e["id"]: e for e in s["eventos"]}
    assert ev["trailer"]["capitalizacion_previa_musd"] == pytest.approx(102.0)        # cierre del día 2 × 1 millón
    assert ev["trailer"]["valor_raa_0_1_musd"] == pytest.approx(102.0 * 0.05)
    assert ev["retraso"]["capitalizacion_previa_musd"] == pytest.approx(105.0 * 2)    # cierre del día 5 × 2 millones
    assert "capitalizacion_previa_musd" not in ev["futuro"]


def test_promedios_dejan_fuera_lo_confundido_y_lo_incompleto():
    acciones = pd.Series([1e6], index=pd.DatetimeIndex([FECHAS[0]]))  # sin zona horaria también sirve
    s = armar(PRECIOS, acciones, BASE, OTROS, OTROS, EVENTOS)
    assert s["promedios"] == {"anuncio": {"n": 1, "raa_0_1_promedio": 0.05},
                              "retraso": {"n": 1, "raa_0_1_promedio": -0.10}}
    assert s["volatilidad_diaria_normal"] == pytest.approx(0.02)   # mediana de 0,01, 0,03 y 0,02
    assert s["ultimo_dato"] == str(FECHAS[-1].date()) and s["tickers"] == ["TTWO", "QQQ", "ESPO", "RBLX"]


def test_sin_acciones_conocidas_antes_del_evento_no_inventa_valor():
    acciones = pd.Series([1e6], index=pd.DatetimeIndex([FECHAS[9]]))
    s = armar(PRECIOS, acciones, BASE, OTROS, OTROS, EVENTOS)
    assert all("valor_raa_0_1_musd" not in e for e in s["eventos"])


def test_guardar_rechaza_nan_y_no_pisa_el_archivo_publicado(tmp_path):
    ruta = tmp_path / "resultados" / "estudio_eventos.json"
    guardar({"eventos": [], "ultimo_dato": "2026-01-16"}, str(ruta))
    assert ruta.read_text(encoding="utf-8").startswith("{")
    antes = ruta.read_bytes()
    with pytest.raises(ValueError):
        guardar({"volatilidad_diaria_normal": float("nan")}, str(ruta))
    assert ruta.read_bytes() == antes
    assert not (tmp_path / "resultados" / "estudio_eventos.json.parcial").exists()
