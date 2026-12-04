# Instrucciones para los fotointérpretes — Validación LULC RF v6 (Jalisco)

Proyecto COBIOCOM LULC (GGGI México). Paquete: `validation/rf_v6_2026-11-30/`. Última actualización: 2026-12-03. Referencias de diseño: `PROTOCOLO_validacion.md`; cuestionario: `CUESTIONARIO_codebook.md`.

## Qué se va a hacer

Cada punto de una muestra de 735 ubicaciones se interpreta visualmente para (1) asignar la clase de cobertura y uso del suelo que realmente se observa y (2) registrar si la vegetación natural del punto fue perturbada entre 2020 y 2025. La interpretación es a ciegas: no se muestra ni se consulta qué clase predijo el mapa. Se asigna la clase que se ve, no la que se supone que el mapa debería haber puesto.

## Archivos del paquete

1. `ceo_plots.csv` — 735 puntos (`PLOTID, LON, LAT`, WGS84) para importar en Collect Earth Online.
2. `rf_sample_points.gpkg` — los mismos puntos con atributos, para QGIS si se prefiere ese entorno.
3. `design_weights.json` — pesos de diseño por estrato; no se modifica.
4. `CUESTIONARIO_codebook.md` y `ceo_survey_codebook.csv` — el cuestionario exacto y los códigos de respuesta.

## Imágenes de referencia

1. Muy alta resolución: Google Earth histórico y mosaicos Planet NICFI del área. Son la fuente principal para la clase y para ver la secuencia temporal.
2. Compuestos Sentinel-2 de temporada húmeda y seca del ciclo del mapa: dan la fenología (la selva seca pierde la hoja en seca; el pastizal se agosta; el cultivo de riego se mantiene verde) que la imagen de muy alta resolución no siempre deja ver.
3. Serie temporal Sentinel-2 anual 2020–2025: sirve para detectar y fechar la perturbación.

## Montaje del proyecto en Collect Earth Online

1. Crear un proyecto nuevo e importar `ceo_plots.csv` como centros de plot.
2. Añadir como capas de imagen los mosaicos Planet NICFI (húmedo y seco) y Sentinel-2; dejar activada la línea de tiempo para poder comparar años.
3. Definir el cuestionario con las preguntas y las reglas de `CUESTIONARIO_codebook.md` (una clase por plot; el módulo de perturbación aparece según la respuesta de vegetación natural).
4. Asignar los plots a los intérpretes. Reservar un 10 % para doble interpretación de control.

## Procedimiento por punto

1. Centrar el plot y observar la imagen de muy alta resolución a escala fija.
2. Contrastar con los compuestos de temporada húmeda y seca para resolver la fenología.
3. Asignar una sola clase, la dominante en el plot (pregunta `clase`).
4. Registrar la confianza (`confianza`). Si no es alta, anotar la segunda clase probable (`clase_2`).
5. Si el plot es o fue vegetación natural, recorrer la serie 2020–2025 y responder el módulo de perturbación (presencia, tipo, agente, destino, año, severidad).
6. Anotar en `notas` cualquier duda, mezcla o particularidad. No consultar el mapa.

## Leyenda y claves visuales

| id | Clase | Qué se ve | Confusiones y cómo resolverlas |
|---:|---|---|---|
| 1 | Bosque templado | Dosel cerrado y texturado en zonas de montaña; verde oscuro en ambas temporadas (pino-encino, coníferas). | Aguacate: el aguacate va en hileras y geometría de huerto, suele estar en laderas convertidas y a menor altitud. Selva seca: la selva pierde la hoja en seca; el bosque templado no. |
| 2 | Selva seca | Dosel cerrado y verde en húmeda, pardo y sin hoja en seca; fuerte caída estacional. | Matorral: más bajo y abierto, con suelo entre individuos. Pastizal: textura lisa, sin dosel. Usar el contraste húmeda–seca. |
| 3 | Matorral | Arbustivo bajo y disperso, con suelo expuesto entre individuos; NDVI bajo en ambas temporadas. | Selva seca joven y pastizal: el matorral tiene porte leñoso disperso; el pastizal es herbáceo y liso. |
| 4 | Pastizal | Herbáceo, liso; verde en húmeda, agostado en seca; potreros, cercas, pastoreo. | Agricultura: el cultivo tiene parcelas geométricas y bordes rectos. Matorral: el pastizal no tiene porte leñoso. |
| 5 | Aguacate | Árboles perennes verde oscuro en hileras regulares, geometría de huerto, caminos y terrazas; frecuente en laderas. | Bosque templado: natural, sin hileras. Observar el patrón geométrico y la red de caminos. |
| 6 | Agave | Rosetas azul-verdosas en hileras muy regulares con suelo descubierto entre surcos; textura lineal marcada; zonas de bajío. | Agricultura y matorral: el agave tiene el patrón de surco lineal y el color azulado característicos. |
| 8 | Agricultura protegida | Estructuras rectangulares muy reflectantes (invernadero, malla sombra, macrotúnel); alta reflectancia, geometría nítida. | Urbano: el urbano mezcla techos, calles y vegetación; la agricultura protegida es un bloque reflectante homogéneo. |
| 10 | Urbano | Edificación, calles e infraestructura; superficies impermeables grises y mezcladas; también suelo expuesto y bancos de material. | Agricultura protegida y suelo agrícola desnudo: buscar la trama urbana (manzanas, vialidades). |
| 12 | Agua | Superficie plana y oscura, baja en infrarrojo; ríos, lagos y embalses. | Sombra de ladera: la sombra sigue el relieve y no tiene lámina de agua. Agua estacional: solo es agua si hay lámina en la fecha de referencia. |
| 13 | Agricultura | Parcelas geométricas de fenología variable (desnudas o verdes según temporada y cultivo); a veces círculos de riego. | Pastizal: la agricultura tiene bordes rectos y rotación. Agave y agricultura protegida: por patrón de surco y por reflectancia. |

## Cómo evaluar la perturbación

El módulo aplica a los puntos cuya cobertura al inicio de la ventana (2020) era vegetación natural: bosque templado, selva seca o matorral. Para esos puntos se recorre la serie 2020–2025 y se decide:

1. Remoción total o cambio de uso (deforestación): la vegetación natural desaparece y el plot pasa a una cobertura no natural (agricultura, aguacate, agave, pastizal inducido, urbano o suelo expuesto). Registrar la clase de destino.
2. Degradación: la vegetación natural pierde cobertura o estructura pero sigue siendo vegetación natural (aclareo, tala selectiva, incendio con recuperación parcial). Registrar la severidad.

Señales del agente:

1. Incendio: superficie carbonizada o ennegrecida, mortalidad de dosel y cicatriz de quema; en la serie Sentinel-2, caída brusca del NDVI y recuperación posterior.
2. Tala: claros nuevos, caminos de arrastre o saca, tocones, y aperturas irregulares dentro del dosel.
3. Expansión agrícola o de plantación: aparición de parcelas, surcos o hileras sobre lo que era vegetación natural.

Fechado: el año de la perturbación es aquel en que el cambio aparece por primera vez de forma inequívoca en la serie. Si no puede determinarse, se marca como no determinable. Si no hay perturbación visible en la ventana, se responde que no hay.

## Casos difíciles

1. Bordes y mezclas: asignar la clase dominante del plot y anotar la segunda en `clase_2`; no promediar clases.
2. Nubes o falta de imagen: si la mejor imagen no permite decidir, registrar calidad de imagen mala y marcar el punto para revisión en lugar de adivinar.
3. Aguacate frente a bosque templado: decidir por el patrón de hileras, terrazas y caminos; el huerto es geométrico.
4. Agave frente a agricultura o matorral: decidir por el surco lineal regular y el color azulado.
5. Pastizal frente a agricultura: decidir por la geometría de parcela y los bordes rectos del cultivo.
6. Agua frente a sombra de ladera: la sombra sigue el relieve y cambia con la fecha de la imagen; el agua tiene lámina.

## Entrega

1. Exportar de Collect Earth Online un CSV con una fila por `PLOTID` y todas las columnas del cuestionario.
2. Entregar también las respuestas originales de la submuestra de doble interpretación.
3. Incluir la bitácora de incidencias (puntos sin imagen utilizable, dudas no resueltas).

## Errores que se deben evitar

1. Asignar la clase que uno cree que el mapa esperaría, en vez de la que se observa.
2. Marcar perturbación por la sola apariencia de la clase, sin evidencia de cambio en la serie.
3. Forzar una clase cuando la imagen no permite decidir; en ese caso se marca calidad mala.
4. Dejar en blanco el módulo de perturbación en puntos de vegetación natural.
