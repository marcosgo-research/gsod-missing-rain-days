# Plan de investigación 2: pluviómetros que marcan cero cuando llueve (GSOD / GHCN-Daily)

## Las tres preguntas (research-depth)
1. **La idea.** En estaciones de GSOD (y por tanto de GHCN-Daily, que las ingiere), los días de lluvia se
   registran como 0 o desaparecen, de modo que el faltante depende de la lluvia; medirlo contra los
   reportes horarios del mismo aeropuerto (METAR/ISD) da una máscara de confianza por estación-año.
2. **El borde.** Los productos (CHIRPS, MSWEP V3) filtran falsos ceros de GSOD con heurísticas y le dan la
   menor prioridad; no encontramos un estudio que mida la tasa de falsos ceros contra una referencia
   co-ubicada ni que siga el error hasta GHCN-Daily. Mu, Rubin y Zou muestran faltantes selectivos para
   calidad del aire en EE.UU., no para lluvia.
3. **El resultado que movería el borde.** Para todas las estaciones GSOD tropicales (y un control
   extratropical), la tasa de días con lluvia según el METAR que GSOD/GHCN registra como 0 o faltante, por
   estación-año, validada contra pluviómetros independientes (IDEAM en Colombia) y con el efecto en una
   estadística de uso común (total anual, días húmedos).

## Lo que ya se sabe (informe de ideas, segunda pasada y revisión)
- Barranquilla (80028099999): GHCN ~0 mm/año 2020-2024 vs 483-1153 mm en 2016-2019; GSOD 2023: 297 ceros
  bandera G, 32 días bandera H, 1 día húmedo, METAR con lluvia en 83 días.
- Barrido mundial 2023 (5,374 estaciones con >= 300 días): días húmedos < mitad de días con lluvia
  reportada en ~2-3 % de estaciones (cota superior; EE.UU. también 2.0 %, así que el indicador no tiene
  piso limpio). Agrupamiento: Chile 5/15, Colombia 5/20, México 8/40, Grecia 5/33.
- Evidencia: carpeta local de evidencias de la segunda revisión (no incluida).

## Paso 1 (pocos días): ¿es real y extendido?
Validar las ~100 estaciones marcadas y un grupo de control emparejado contra los reportes horarios ISD del
mismo aeropuerto, con controles positivo (Barranquilla 2023) y negativo (estaciones ASOS de EE.UU. con
pluviómetro automático), y contra pluviómetros del IDEAM donde existan.
**Seguir si** el METAR confirma falsos ceros (>= 30 % de días con lluvia METAR registrados como 0 o
faltantes) en al menos ~20 estaciones fuera de Barranquilla, y el control negativo no los muestra.
