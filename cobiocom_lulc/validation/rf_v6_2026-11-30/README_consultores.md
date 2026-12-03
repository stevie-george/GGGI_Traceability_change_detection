# Validación independiente — Mapa LULC RF v6 (Jalisco)

**Objetivo.** Estimar la exactitud real del mapa de producción (RF v6) con una muestra
probabilística independiente, siguiendo buenas prácticas (Olofsson et al. 2014). El
resultado será la exactitud global y por clase **ajustada por área, con IC 95%**.

**Importante — interpretación a CIEGAS.** NO se les muestra qué clase predijo el mapa en
cada punto. Cada intérprete asigna la clase que **realmente ve** en el punto, usando
imágenes de alta resolución + los compuestos Sentinel-2 (verde/seco) de referencia. Esto
evita sesgar la respuesta hacia el mapa.

## Archivos
- `ceo_plots.csv` — 735 puntos (`PLOTID, LON, LAT`, WGS84) para importar en **Collect Earth Online**.
- `rf_sample_points.gpkg` — los mismos puntos con atributos (para QGIS si se prefiere).
- `design_weights.json` — `N_h` (píxeles de la clase en el mapa) y `n_h` (puntos) por estrato; necesario para el estimador ajustado por área. **No modificar.**

## Diseño
Muestreo **estratificado aleatorio** por la clase que el mapa RF asigna (10 estratos).
Asignación proporcional al área con piso de 50 puntos/clase para que las clases raras
(agave, aguacate, urbano, agua, agricultura protegida) tengan suficiente muestra.

| id | Clase | puntos |
|----|-------|-------:|
| 1  | Bosque templado | 123 |
| 2  | Selva seca (bosque tropical seco) | 123 |
| 3  | Matorral | 50 |
| 4  | Pastizal | 106 |
| 5  | Aguacate (plantación) | 50 |
| 6  | Agave (plantación) | 50 |
| 8  | Agricultura protegida (invernadero/malla) | 50 |
| 10 | Urbano / asentamiento | 50 |
| 12 | Cuerpo de agua | 50 |
| 13 | Agricultura (anual + otro perenne) | 83 |
| | **Total** | **735** |

## Procedimiento por punto
1. Observar el punto en alta resolución (y los compuestos S2 verde/seco para fenología).
2. Asignar **una** clase de la lista (la dominante en el píxel/plot).
3. Si hay duda legítima (borde, mezcla), registrar la 2ª clase más probable en notas.
4. No consultar el mapa RF.

## Montaje en Collect Earth Online
1. Crear proyecto → importar `ceo_plots.csv` como centros de plot.
2. Definir la pregunta de encuesta con las 10 clases de arriba (una respuesta por plot).
3. Asignar intérpretes; repartir los 735 plots (≈1–2 min/plot).
4. Exportar las respuestas (CSV con `PLOTID` + clase interpretada) y devolverlas.

## Después (nosotros)
Con `PLOTID → clase_verdad` + `design_weights.json` calculamos la matriz de confusión
ajustada por área, exactitud de usuario/productor por clase e IC 95%. Más adelante, cuando
exista un modelo espacial válido, se añade el estrato de desacuerdo para comparar mapas
sobre la MISMA verdad (prueba de McNemar).
