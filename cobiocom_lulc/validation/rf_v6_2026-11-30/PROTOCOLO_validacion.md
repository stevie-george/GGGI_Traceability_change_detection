# Protocolo de validación independiente — Mapa LULC RF v6

Proyecto COBIOCOM LULC (GGGI México). Producto evaluado: RandomForest `manual_b3_v6`, Jalisco, ciclo de mapeo 2025. Última actualización: 2026-12-03. Paquete de muestra asociado: `validation/rf_v6_2026-11-30/`.

## Objetivo

Estimar la exactitud del mapa de producción con una muestra probabilística independiente e interpretada a ciegas, y producir una base de referencia de perturbación de la vegetación natural (remoción, deforestación y degradación) sobre los mismos puntos. El primer resultado es la matriz de confusión ajustada por área con exactitud global, de usuario y de productor e intervalos de confianza del 95 % (Olofsson et al., 2014). El segundo es un registro por punto de la perturbación observada en la ventana 2020–2025, con su tipo, agente, destino y año, que caracteriza la incidencia de disturbio por estrato y constituye la verdad de referencia para la capa de alertas de deforestación.

## Producto evaluado

El mapa es un ráster de clase por píxel a 10 m (EPSG:6372) con diez clases agrupadas, derivado de compuestos Sentinel-2 de temporada húmeda (septiembre–noviembre 2025) y seca (marzo–mayo 2026) más elevación y pendiente. El estado de cobertura que representa el mapa corresponde al cierre de ese ciclo. La validación evalúa la versión limpia del mapa, que es la publicada en la plataforma.

## Diseño de muestreo

Muestreo estratificado aleatorio por la clase que el mapa asigna a cada píxel (diez estratos). La asignación es proporcional al área de cada clase con un piso de 50 puntos por clase, de modo que las clases raras (aguacate, agave, agricultura protegida, urbano, agua) reciban muestra suficiente para estimar su exactitud de usuario. El sorteo es aleatorio uniforme sin reemplazo dentro de cada estrato (semilla 42, 266 tiles, 1 104 919 435 píxeles válidos), con el centro de cada píxel seleccionado como centro del plot. El tamaño total es 735 puntos.

| id | Clase | Área (px) | % área | n |
|---:|---|---:|---:|---:|
| 1 | Bosque templado | 227 278 114 | 20,57 | 123 |
| 2 | Selva seca | 225 699 859 | 20,43 | 123 |
| 3 | Matorral | 84 558 349 | 7,65 | 50 |
| 4 | Pastizal | 194 793 470 | 17,63 | 106 |
| 5 | Aguacate | 48 094 387 | 4,35 | 50 |
| 6 | Agave | 69 931 345 | 6,33 | 50 |
| 8 | Agricultura protegida | 5 493 986 | 0,50 | 50 |
| 10 | Urbano | 38 673 373 | 3,50 | 50 |
| 12 | Agua | 56 917 501 | 5,15 | 50 |
| 13 | Agricultura | 153 479 051 | 13,89 | 83 |
|  | Total | 1 104 919 435 |  | 735 |

La población por estrato (`N_h`, píxeles de la clase en el mapa) y el tamaño de muestra (`n_h`) se conservan en `design_weights.json` y son necesarios para los estimadores ajustados por área. No se modifican.

## Datos de referencia

La interpretación se apoya en varias fuentes, en orden de prioridad:

1. Imágenes de muy alta resolución: Google Earth histórico y mosaicos Planet NICFI (que cubren el área de estudio), para identificar la clase y para reconstruir la secuencia temporal del plot.
2. Compuestos Sentinel-2 de temporada húmeda y seca del ciclo del mapa, para leer la fenología (caducidad de la selva seca, senescencia del pastizal, patrón de riego) que la imagen de muy alta resolución no siempre revela.
3. Serie temporal Sentinel-2 anual 2020–2025, para detectar y fechar la perturbación.

Las etiquetas de entrenamiento del clasificador no se usan como referencia. La predicción del mapa en cada punto no se muestra al intérprete.

## Unidad y regla de interpretación

La unidad es el plot centrado en el píxel seleccionado. El intérprete asigna una sola clase, la dominante en el plot, de las diez de la leyenda. Si el plot es un borde o una mezcla sin clase dominante clara, registra la clase dominante y anota la segunda clase más probable. La interpretación es ciega respecto del mapa.

## Ventana de observación y módulo de perturbación

Sobre cada punto se evalúa, además de la clase, si la vegetación natural (bosque templado, selva seca o matorral) presente al inicio de la ventana fue perturbada dentro del periodo 2020–2025. Las categorías son:

1. Remoción total o cambio de uso (deforestación): conversión de vegetación natural a una cobertura no natural —agricultura, plantación de aguacate o agave, pastizal inducido, o urbano y suelo expuesto—. Es un cambio de uso del suelo persistente.
2. Degradación: pérdida parcial de la estructura o la cobertura de la vegetación natural sin cambio de uso, por aclareo, tala selectiva o incendio con recuperación parcial.

El agente de la perturbación se registra por separado e incluye, de forma explícita, incendio y tala:

1. Incendio: superficie carbonizada, mortalidad de dosel y cicatriz de quema; en la serie Sentinel-2, caída brusca del NDVI seguida de recuperación.
2. Tala: claros nuevos, caminos de arrastre o saca, tocones y aperturas irregulares del dosel.
3. Expansión agrícola o de plantación, asentamiento, u otro.

Cuando hay remoción se registra la clase de destino (a qué se convirtió el plot) y el año aproximado en que la perturbación aparece por primera vez en la serie. El módulo no aplica a puntos cuya cobertura al inicio de la ventana ya era no natural (agua, urbano, agrícola, plantación establecida antes de 2020).

## Reglas de decisión

1. Clase dominante del plot; ante mezcla legítima, clase dominante más segunda clase en notas.
2. Interpretación ciega: no se consulta la predicción del mapa.
3. Perturbación: se marca solo con evidencia visible en las imágenes (cambio de cobertura entre fechas, cicatriz de incendio, claros de tala); no se infiere de la sola clase del mapa.
4. Fechado: el año de la perturbación es aquel en que el cambio aparece por primera vez de forma inequívoca; si no es determinable, se registra como tal.
5. Agua estacional y sombra de ladera: un cuerpo de agua estacional se interpreta como agua solo si hay lámina de agua en la fecha de referencia; una sombra de ladera no es agua.
6. Calidad de la imagen de referencia: si la mejor imagen disponible no permite decidir, se registra la calidad como mala y el punto se marca para revisión, en lugar de forzar una respuesta.

## Control de calidad

1. Calibración inicial: antes de repartir la muestra, el equipo interpreta en conjunto un lote común de puntos de ejemplo (no pertenecientes a la muestra) para homogeneizar criterios de clase y de perturbación.
2. Concordancia entre intérpretes: una submuestra aleatoria del 10 % se interpreta de forma independiente por un segundo intérprete; se reporta la concordancia (índice de acuerdo) y se concilian las discrepancias.
3. Revisión de baja confianza: los puntos con confianza baja o calidad de imagen mala se revisan en una segunda pasada por el responsable técnico.
4. Trazabilidad: se conserva la respuesta original de cada intérprete antes de cualquier conciliación.

## Estimadores y análisis

Con la correspondencia `PLOTID → clase observada` y `design_weights.json` se construye la matriz de confusión ajustada por área y se estiman la exactitud global, la de usuario y la de productor por clase, con intervalos de confianza del 95 %, siguiendo Olofsson et al. (2014). Los polígonos de entrenamiento quedan fuera del cálculo. Para el módulo de perturbación se reporta la incidencia por tipo y agente, estratificada con los mismos pesos de diseño, y se conserva el registro por punto como referencia para evaluar la capa de alertas cuando exista; en esa etapa se añadirá, sobre la misma verdad de referencia, la comparación de mapas mediante la prueba de McNemar.

## Entregables de los consultores

1. Exportación de Collect Earth Online con una fila por `PLOTID` y todos los campos del cuestionario (`CUESTIONARIO_codebook.md`).
2. Las respuestas originales de la submuestra de concordancia.
3. Una bitácora breve de incidencias (puntos sin imagen utilizable, dudas no resueltas).

## Cronograma y roles

El responsable técnico prepara el proyecto y el lote de calibración, reparte la muestra y ejecuta el análisis. Los fotointérpretes realizan la interpretación y la entrega. A un ritmo de 1–2 minutos por punto para la clase, más el tiempo del módulo de perturbación donde aplica, 735 puntos representan del orden de una a dos semanas-persona de trabajo.

## Referencias

Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. Remote Sensing of Environment, 148, 42–57.

Stehman, S. V. (2014). Estimating area and map accuracy for stratified random sampling when the strata are different from the map classes. International Journal of Remote Sensing, 35(13), 4923–4939.

Cohen, J. (1960). A coefficient of agreement for nominal scales. Educational and Psychological Measurement, 20(1), 37–46.
