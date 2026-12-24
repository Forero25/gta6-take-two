# ¿Cuánto vale un anuncio de GTA VI en la bolsa?

GTA VI no cotiza en bolsa: cotiza Take-Two Interactive (TTWO, Nasdaq), dueña de Rockstar Games. Este repositorio mide cómo reaccionó la acción a cada anuncio del juego, desde que se confirmó su desarrollo (febrero de 2022) hasta su lanzamiento (19 de noviembre de 2026), separando el anuncio del movimiento normal del mercado.

## Resultado

Lo que movió a Take-Two fueron los anuncios sobre el juego y su calendario, no los tráilers. Cifras de `resultados/estudio_eventos.json`, que el flujo recalcula cada día hábil; `tests/test_readme.py` falla si esta tabla o las cifras del texto dejan de coincidir con ese archivo. El retorno anormal (RA) es lo que TTWO se movió por encima o por debajo de lo que esperaba el modelo de mercado; en un día normal, ese residuo tiene una desviación de 1,7 % (mediana de los eventos). El valor en dólares es la capitalización al cierre previo al día 0 por el RA acumulado [0, 1].

| Evento | Día 0 | RA acumulado [0, 1] | t | p empírico | Millones de US$ | Placebo (RBLX) |
|---|---|---|---|---|---|---|
| Rockstar confirma que el próximo GTA está en desarrollo | 2022-02-04 | +7,3 % | 3,04 | 0,012 | +1.380 | +3,1 % |
| Se filtran 90 videos del juego en desarrollo (domingo) | 2022-09-19 | −1,8 % | −0,59 | 0,483 | −382 | −7,8 % |
| Rockstar anuncia el primer tráiler para diciembre (antes de la apertura) | 2023-11-08 | +7,8 % | 3,07 | 0,016 | +1.795 | +10,4 % |
| Tráiler 1, publicado de noche tras filtrarse; fecha: 2025 | 2023-12-05 | +0,1 % | 0,05 | 0,951 | +33 | −2,1 % |
| Take-Two acota el lanzamiento a otoño de 2025 (con el reporte anual) *(confundido)* | 2024-05-17 | +2,9 % | 1,43 | 0,097 | +734 | +2,2 % |
| Primer aplazamiento: de otoño de 2025 al 26 de mayo de 2026 | 2025-05-02 | −4,7 % | −2,04 | 0,029 | −1.933 | +3,1 % |
| Tráiler 2, sin aviso previo, durante la sesión | 2025-05-06 | +0,6 % | 0,25 | 0,731 | +230 | −1,8 % |
| Segundo aplazamiento: al 19 de noviembre de 2026 (con el reporte trimestral) *(confundido)* | 2025-11-07 | −8,7 % | −3,69 | 0,008 | −4.044 | +1,6 % |
| Take-Two confirma el 19 de noviembre (con el reporte anual) *(confundido)* | 2026-05-22 | −8,9 % | −3,89 | < 0,005 | −3.909 | −2,8 % |
| Rockstar anuncia la preventa para el 25 de junio | 2026-06-18 | +3,7 % | 1,57 | 0,102 | +1.559 | −2,9 % |
| Salen las reseñas de la crítica (la víspera del lanzamiento) | 2026-11-18 | +3,5 % | 1,22 | 0,185 | +1.318 | +8,2 % |
| Lanzamiento de GTA VI | 2026-11-19 | +0,2 % | 0,06 | 0,954 | +66 | +7,4 % |

- **Anuncios y fechas sí, tráilers no.** La confirmación del desarrollo y el anuncio del primer tráiler subieron más de 7 % en dos sesiones (p empírico de 0,012 y 0,016); los dos tráilers, menos de 1 % (p de 0,951 y 0,731). Contra el ETF de videojuegos ESPO, esos dos anuncios siguen en +5,9 % y +6,5 %.
- **El primer aplazamiento**, sin reporte de la empresa de por medio, restó 4,7 % (p = 0,029). Las dos caídas cercanas a 9 % llegaron junto con un reporte trimestral o anual: mezclan el juego con los resultados y por eso se marcan como confundidas.
- **Las reseñas y el lanzamiento no sorprendieron:** +3,5 % y +0,2 %, dentro de lo normal.
- **El placebo no siempre está quieto.** Roblox tuvo retornos anormales de +10,4 % el día del anuncio del tráiler y de +8,2 % y +7,4 % en las reseñas y el lanzamiento: son movimientos propios de Roblox ese día, y recuerdan que un solo evento puede coincidir con otras noticias.

Artículo: [ES](https://nicolasforero.pages.dev/escritos/gta-vi-take-two/) · [EN](https://nicolasforero.pages.dev/en/writing/gta-vi-take-two/).

## Método

Estudio de eventos con modelo de mercado (MacKinlay, 1997):

1. **Eventos** (`src/eventos.py`): 12 eventos con fecha, hora y fuente, de la confirmación del desarrollo al lanzamiento (incluye una filtración y el día de las reseñas de la crítica). El día 0 es la primera sesión en la que el mercado pudo reaccionar.
2. **Retorno normal:** regresión del retorno de TTWO sobre el del Nasdaq-100 (QQQ) en 250 sesiones que terminan 21 sesiones antes del día 0, sin los días cercanos a otros anuncios.
3. **Retorno anormal:** lo observado menos lo que el modelo esperaba ese día; se acumula en ventanas de [0, 1], [-1, 1] y [0, 5] sesiones.
4. **Pruebas:** estadístico t con la volatilidad de los residuos, y percentil del movimiento frente a los días normales.
5. **Robustez:** el mismo cálculo contra el ETF de videojuegos ESPO, y un placebo con Roblox (RBLX), una acción de videojuegos que no debería reaccionar a GTA VI. Electronic Arts no sirve de placebo: su compra se anunció en septiembre de 2025 y dejó de cotizar en agosto de 2026.

El flujo de GitHub Actions corre cada día hábil después del cierre de Nueva York, así que el evento del lanzamiento se completa solo a medida que pasan las sesiones.

Además: un **p empírico** para cada ventana de dos sesiones (la proporción de pares de sesiones normales de la estimación que se movieron tanto o más, sin suponer normalidad) y el **camino** del retorno anormal acumulado de la sesión −10 a la +10, para ver anticipación o digestión lenta. El día de las reseñas de la crítica (18-nov-2026) se estudia como un evento aparte del lanzamiento.

## Lo que este proyecto no hace

- **No atribuye todo al juego en los eventos "confundidos".** Tres anuncios llegaron junto con un reporte trimestral; su reacción mezcla GTA VI con el resto de los resultados y se reporta aparte.
- **No es una recomendación de inversión.** Describe reacciones pasadas; no pronostica el precio.
- **No publica precios.** Los precios ajustados se descargan de Yahoo Finance en cada corrida y no se guardan; el repositorio solo contiene retornos anormales y estadísticas.
- **No mide ventas del juego.** Take-Two las reportará en su próximo informe trimestral.

## Reproducir

```
pip install -r requirements.txt
pytest
python src/correr.py
```

## Datos y licencias

- **Precios:** Yahoo Finance, descargados con [yfinance](https://github.com/ranaroussi/yfinance) en cada corrida (precios ajustados por dividendos y divisiones). Son para uso personal según los términos de Yahoo; por eso no se guardan ni se redistribuyen: el repositorio solo publica retornos anormales y estadísticas derivadas.
- **Fechas de los eventos:** la fuente de cada una está en el campo `fuente` de `src/eventos.py` (comunicados de Rockstar y Take-Two, Reuters, Bloomberg y CNBC).
- **Código:** licencia MIT.
