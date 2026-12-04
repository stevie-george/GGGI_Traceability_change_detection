# Paquete de validación independiente — Mapa LULC RF v6 (Jalisco)

Proyecto COBIOCOM LULC (GGGI México). Ciclo de mapeo 2025. Última actualización: 2026-12-03.

Muestra probabilística independiente, interpretada a ciegas en Collect Earth Online, para estimar la exactitud del mapa de producción (RandomForest `manual_b3_v6`) ajustada por área con IC 95 % (Olofsson et al., 2014), y para registrar la perturbación de la vegetación natural (remoción, deforestación y degradación, con signos de incendio y tala) sobre los mismos puntos.

## Documentos

1. `PROTOCOLO_validacion.md` — diseño del muestreo, datos de referencia, ventana de observación, control de calidad y estimadores.
2. `INSTRUCCIONES_consultores.md` — procedimiento paso a paso, montaje en Collect Earth Online, claves visuales por clase y evaluación de la perturbación.
3. `CUESTIONARIO_codebook.md` — preguntas, opciones codificadas y reglas de visibilidad del cuestionario.

## Datos

1. `ceo_plots.csv` — 735 puntos (`PLOTID, LON, LAT`, WGS84) para importar en Collect Earth Online.
2. `rf_sample_points.gpkg` — los mismos puntos con atributos, para QGIS.
3. `design_weights.json` — `N_h` (píxeles de la clase en el mapa) y `n_h` (puntos) por estrato; necesario para el estimador ajustado por área. No modificar.
4. `ceo_survey_codebook.csv` — el cuestionario en formato legible por máquina.

## Diseño en breve

Muestreo estratificado aleatorio por la clase del mapa (diez estratos), asignación proporcional al área con piso de 50 puntos por clase, 735 puntos en total (semilla 42).

| id | Clase | puntos |
|---:|---|---:|
| 1 | Bosque templado | 123 |
| 2 | Selva seca | 123 |
| 3 | Matorral | 50 |
| 4 | Pastizal | 106 |
| 5 | Aguacate | 50 |
| 6 | Agave | 50 |
| 8 | Agricultura protegida | 50 |
| 10 | Urbano | 50 |
| 12 | Agua | 50 |
| 13 | Agricultura | 83 |
|  | Total | 735 |

## Entrega

Exportación de Collect Earth Online con una fila por `PLOTID` y todas las columnas del cuestionario, las respuestas originales de la submuestra de doble interpretación (10 %) y una bitácora de incidencias. Con esa tabla y `design_weights.json` se calcula la matriz de confusión ajustada por área y la incidencia de perturbación por estrato.
