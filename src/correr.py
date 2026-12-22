"""Descarga precios ajustados, corre el estudio y guarda solo resultados derivados.

Los precios vienen de Yahoo Finance (vía yfinance) y no se guardan en el repositorio:
se publican únicamente retornos anormales y estadísticas.
"""
import json, os, sys
from datetime import date, timedelta
import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(__file__))
from eventos import EVENTOS
from estudio import estudio, retornos

TICKERS = ["TTWO", "QQQ", "ESPO", "RBLX"]   # acción, Nasdaq-100, ETF de videojuegos, placebo
# Placebo: Roblox, videojuegos sin relación con GTA VI. EA no sirve: su compra se anunció en sept. 2025
# y dejó de cotizar el 4-ago-2026.
INICIO = "2020-06-01"


def descargar():
    import time
    import yfinance as yf
    fin = (date.today() + timedelta(days=1)).isoformat()
    series = {}
    for t in TICKERS:  # uno por uno: la descarga en paralelo de yfinance falla con "database is locked"
        for intento in range(3):
            d = yf.download(t, start=INICIO, end=fin, auto_adjust=True, progress=False, threads=False)
            if len(d):
                series[t] = d["Close"].squeeze()
                break
            time.sleep(5)
        else:
            raise SystemExit(f"No se pudo descargar {t}")
    df = pd.DataFrame(series).dropna(subset=["TTWO", "QQQ"])
    if len(df) < 1000:
        raise SystemExit(f"Muy pocas sesiones: {len(df)}")
    for intento in range(3):  # sin acciones en circulación no hay valor en dólares: también se reintenta
        acciones = yf.Ticker("TTWO").get_shares_full(start=INICIO, end=fin)
        if acciones is not None and len(acciones):
            break
        time.sleep(5)
    else:
        raise SystemExit("No se pudieron descargar las acciones en circulación de TTWO")
    return df, acciones


def armar(precios: pd.DataFrame, acciones: pd.Series, base: dict, sector: dict, placebo: dict, eventos=EVENTOS) -> dict:
    """Junta los tres estudios por evento, valora el RA acumulado [0, 1] en dólares y promedia por tipo.

    Valor = capitalización al cierre previo al día 0 (precio por acciones en circulación conocidas hasta el día 0)
    por el RA acumulado [0, 1]. Los promedios usan solo eventos no confundidos y con ventana [0, 1] completa.
    """
    acciones = acciones.sort_index()
    idx = pd.to_datetime(acciones.index)
    acciones.index = (idx.tz_localize(None) if idx.tz is not None else idx).normalize()
    salida = {"ultimo_dato": str(precios.index[-1].date()), "tickers": list(precios.columns), "eventos": []}
    for e in eventos:
        b = base[e["id"]]
        fila = {**e, "mercado": b, "sector": sector[e["id"]], "placebo": placebo[e["id"]]}
        if b and b["0_1"]:
            d = pd.Timestamp(b["dia0_efectivo"])
            prev = precios.index[precios.index < d][-1]
            n = acciones[acciones.index <= d]
            if len(n):
                cap = float(precios.loc[prev, "TTWO"]) * float(n.iloc[-1])
                fila["capitalizacion_previa_musd"] = cap / 1e6
                fila["valor_raa_0_1_musd"] = cap * b["0_1"]["raa"] / 1e6
        salida["eventos"].append(fila)
    limpios = [f for f in salida["eventos"] if not f["confundido"] and f["mercado"] and f["mercado"]["0_1"]]
    salida["promedios"] = {}
    for t in sorted({f["tipo"] for f in limpios}):
        v = [f["mercado"]["0_1"]["raa"] for f in limpios if f["tipo"] == t]
        salida["promedios"][t] = {"n": len(v), "raa_0_1_promedio": float(np.mean(v))}
    salida["volatilidad_diaria_normal"] = float(np.median([f["mercado"]["sigma"] for f in salida["eventos"] if f["mercado"]]))
    return salida


def guardar(salida: dict, ruta="resultados/estudio_eventos.json"):
    """JSON estricto (un NaN o un infinito no es JSON válido y rompería la lectura del sitio) y escritura atómica:
    si algo falla, el archivo publicado queda como estaba."""
    os.makedirs(os.path.dirname(ruta) or ".", exist_ok=True)
    parcial = ruta + ".parcial"
    try:
        with open(parcial, "w", encoding="utf-8") as f:
            json.dump(salida, f, ensure_ascii=False, indent=1, allow_nan=False)
        os.replace(parcial, ruta)
    finally:
        if os.path.exists(parcial):
            os.remove(parcial)


def main():
    precios, acciones = descargar()
    r = retornos(precios)
    base = estudio(r, EVENTOS, "TTWO", "QQQ")
    sector = estudio(r, EVENTOS, "TTWO", "ESPO")
    placebo = estudio(r, EVENTOS, "RBLX", "QQQ")   # Roblox no debería reaccionar a GTA VI
    salida = armar(precios, acciones, base, sector, placebo)
    guardar(salida)
    for f in salida["eventos"]:
        m = f["mercado"]
        if m:
            w = m["0_1"]
            print(f"{f['id']:20s} d0={m['dia0_efectivo']} RA0={m['d0']['raa']*100:6.2f}% t={m['d0']['t']:6.2f} "
                  f"RAA[0,1]={(w['raa']*100 if w else float('nan')):6.2f}% pct={m['percentil_abs']:.3f}")


if __name__ == "__main__":
    main()
