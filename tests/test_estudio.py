import os, sys
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from estudio import un_evento, ajustar
from eventos import EVENTOS


def serie(n=400, beta=1.3, choque=0.10, dia=350, semilla=1):
    rng = np.random.default_rng(semilla)
    fechas = pd.bdate_range("2023-01-02", periods=n)
    m = rng.normal(0, 0.01, n)
    a = 0.0002 + beta * m + rng.normal(0, 0.012, n)
    a[dia] += choque
    return pd.DataFrame({"TTWO": a, "QQQ": m}, index=fechas), fechas[dia]


def test_recupera_beta():
    r, _ = serie()
    a, b, s, _ = ajustar(r.TTWO.values, r.QQQ.values)
    assert abs(b - 1.3) < 0.15 and abs(s - 0.012) < 0.002


def test_detecta_el_choque_y_lo_marca_como_raro():
    r, d = serie(choque=0.10)
    out = un_evento(r, "TTWO", "QQQ", str(d.date()))
    assert abs(out["d0"]["raa"] - 0.10) < 0.03
    assert out["d0"]["t"] > 5 and out["percentil_abs"] > 0.99


def test_sin_choque_no_hay_efecto():
    r, d = serie(choque=0.0, semilla=3)
    out = un_evento(r, "TTWO", "QQQ", str(d.date()))
    assert abs(out["d0"]["t"]) < 3


def test_ventana_incompleta_queda_vacia():
    r, _ = serie(n=400)
    out = un_evento(r, "TTWO", "QQQ", str(r.index[-1].date()))
    assert out["d0"] is not None and out["0_5"] is None


def test_eventos_bien_formados():
    ids = [e["id"] for e in EVENTOS]
    assert len(ids) == len(set(ids))
    for e in EVENTOS:
        assert e["dia0"] >= e["fecha"] and pd.Timestamp(e["dia0"]).day_of_week < 5


def test_camino_y_p_empirico():
    r, d = serie(choque=0.10)
    out = un_evento(r, "TTWO", "QQQ", str(d.date()))
    assert out["0_1"]["p_empirico"] < 0.01
    c = out["camino"]
    assert min(c) == -10 and max(c) == 10
    assert c[0] - c[-1] > 0.07  # el salto está en el día 0
    r2, d2 = serie(choque=0.0, semilla=3)
    assert un_evento(r2, "TTWO", "QQQ", str(d2.date()))["0_1"]["p_empirico"] > 0.05


def test_excluye_otros_eventos_de_la_estimacion():
    # Un choque de otro evento dentro de la ventana de estimación inflaría la sigma y escondería el efecto;
    # al excluirlo se quitan sus ±5 sesiones (11 días) y la sigma vuelve a la del ruido.
    r, d = serie(choque=0.10)
    otro = r.index[200]
    r.loc[otro, "TTWO"] += 0.25
    sin = un_evento(r, "TTWO", "QQQ", str(d.date()))
    con = un_evento(r, "TTWO", "QQQ", str(d.date()), excluir=[str(otro.date())])
    assert con["n_estimacion"] == sin["n_estimacion"] - 11
    assert sin["sigma"] > 1.3 * con["sigma"]
    assert abs(con["sigma"] - 0.012) < 0.002
    assert con["d0"]["t"] > sin["d0"]["t"]
