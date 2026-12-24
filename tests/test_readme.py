"""La tabla del README tiene que decir lo mismo que resultados/estudio_eventos.json.

El flujo diario recalcula el JSON; si una corrida cambiara alguna cifra (otra fuente de precios, un ajuste de Yahoo,
un cambio en el método), el README quedaría citando números viejos sin que nada lo avise. Esta prueba compara cada
fila de la tabla con el JSON, con el mismo redondeo y formato colombiano del README. El flujo corre pytest antes de
recalcular, así que un cambio en las cifras pone en rojo la corrida siguiente.
"""
import json
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parents[1]


def _leer():
    with open(RAIZ / "resultados" / "estudio_eventos.json", encoding="utf-8") as f:
        r = json.load(f)
    texto = (RAIZ / "README.md").read_text(encoding="utf-8")
    return r, texto


def _filas(texto: str) -> list[list[str]]:
    """Filas de la tabla de resultados (las que empiezan con | y tienen una fecha en la segunda columna)."""
    filas = []
    for linea in texto.splitlines():
        celdas = [c.strip() for c in linea.strip().strip("|").split("|")]
        if len(celdas) == 7 and re.fullmatch(r"\d{4}-\d{2}-\d{2}", celdas[1]):
            filas.append(celdas)
    return filas


def pct(x: float) -> str:
    """+7,3 % con signo menos tipográfico, como en el README."""
    return f"{x * 100:+.1f} %".replace(".", ",").replace("-", "−")


def dec(x: float, n: int = 2) -> str:
    return f"{x:.{n}f}".replace(".", ",").replace("-", "−")


def p_emp(p: float) -> str:
    return "< 0,005" if p < 0.005 else dec(p, 3)


def musd(x: float) -> str:
    s = f"{round(x):+,}".replace(",", ".")
    return s.replace("-", "−")


def test_formatos():
    assert pct(0.07336) == "+7,3 %" and pct(-0.0466) == "−4,7 %"
    assert musd(1380.4) == "+1.380" and musd(-4044.2) == "−4.044" and musd(33.2) == "+33"
    assert p_emp(0.0012) == "< 0,005" and p_emp(0.012048) == "0,012"


def test_la_tabla_del_readme_coincide_con_el_json():
    r, texto = _leer()
    filas = _filas(texto)
    eventos = r["eventos"]
    assert len(filas) == len(eventos), "la tabla del README no tiene una fila por evento"
    for celdas, e in zip(filas, eventos):
        m = e["mercado"]["0_1"]
        esperado = [e["dia0"], pct(m["raa"]), dec(m["t"]), p_emp(m["p_empirico"]), musd(e["valor_raa_0_1_musd"]),
                    pct(e["placebo"]["0_1"]["raa"])]
        assert celdas[1:] == esperado, f"fila del {e['dia0']} desactualizada: README {celdas[1:]} · JSON {esperado}"
        assert ("*(confundido)*" in celdas[0]) == bool(e["confundido"]), e["dia0"]


def test_cifras_del_texto():
    r, texto = _leer()
    vol = dec(r["volatilidad_diaria_normal"] * 100, 1)
    assert f"una desviación de {vol} %" in texto
    sector = {e["id"]: pct(e["sector"]["0_1"]["raa"]) for e in r["eventos"]}
    anuncios = [e for e in r["eventos"] if e["tipo"] == "anuncio" and not e["confundido"]][:2]
    assert f"siguen en {sector[anuncios[0]['id']]} y {sector[anuncios[1]['id']]}" in texto
