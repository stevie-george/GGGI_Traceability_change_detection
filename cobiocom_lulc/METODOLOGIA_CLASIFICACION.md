# Metodología de clasificación de cobertura y uso del suelo — COBIOCOM

Proyecto COBIOCOM LULC (GGGI México). Modelo de producción: RandomForest `manual_b3_v6`. Última actualización: 2026-12-03. Alcance: corredor de ocho estados, con Jalisco, Michoacán y Colima procesados a la fecha.

## Objetivo y alcance

Producir un mapa de cobertura y uso del suelo a 10 m de resolución para el corredor COBIOCOM, con discriminación explícita de aguacate y agave, como insumo de la herramienta de alertas de deforestación. El producto por estado es un ráster de clase por píxel con diez clases agrupadas y un ráster de confianza asociado. La metodología comprende cuatro etapas secuenciales —preparación de predictores, clasificación supervisada, limpieza espacial y validación independiente— seguidas de la publicación en la plataforma Google Earth Engine / Streamlit.

## Clases

| id | Clase | Descripción |
|---:|---|---|
| 1 | Bosque templado | Bosque de pino-encino y coníferas |
| 2 | Selva seca | Selva baja caducifolia |
| 3 | Matorral | Matorral xerófilo |
| 4 | Pastizal | Pastizal natural e inducido |
| 5 | Aguacate | Plantación de aguacate |
| 6 | Agave | Plantación de agave tequilero |
| 8 | Agricultura protegida | Invernadero, macrotúnel y malla sombra |
| 10 | Urbano | Asentamientos e infraestructura; suelo expuesto |
| 12 | Agua | Ríos, lagos y embalses |
| 13 | Agricultura | Cultivos anuales y otros perennes |

## Datos de entrada

El sustrato de predicción se genera por tile de 20 km (EPSG:6372, 10 m):

1. Compuestos Sentinel-2 bi-estacionales de las temporadas húmeda y seca, sin nubes, obtenidos de Microsoft Planetary Computer (`s2_export.py`).
2. Índices espectrales por temporada: NDVI, NDRE, NDMI, MNDWI, BSI y EVI, con sus diferencias estacionales.
3. Elevación y pendiente del Copernicus DEM GLO-30, añadidas por tile (`add_dem.py`).

El resultado es un apilado de 36 predictores por píxel (`<tile>_features.tif` más `<tile>_dem.tif`). Las etiquetas de entrenamiento son polígonos de interpretación (`labels_merged.gpkg`) complementados con muestras negativas de productos de referencia de cobertura.

## Entrenamiento del clasificador

1. Extraer los 36 predictores bajo cada polígono de entrenamiento para formar una tabla de ejemplos (clase y predictores).
2. Balancear las clases por submuestreo a 40 000 píxeles por clase (400 000 píxeles, 235 tiles).
3. Entrenar un clasificador RandomForest (scikit-learn; Breiman, 2001) sobre las diez clases agrupadas.
4. Estimar la exactitud por validación cruzada con bloqueo espacial GroupKFold por identificador de tile (k = 5; Roberts et al., 2017), con lo que cada pliegue se evalúa en tiles no vistos. Métricas out-of-fold: exactitud 0,776 y F1 por clase.
5. Persistir el modelo (`rf_model.pkl`) junto con la lista ordenada de predictores y clases.

## Inferencia

1. Para cada tile, leer el apilado de predictores y el DEM y ordenar las bandas según el modelo (`infer.py`).
2. Predecir por bloques con `predict_proba`, obteniendo la clase por máxima probabilidad y la confianza como la probabilidad máxima escalada a 0–100.
3. Escribir el ráster de clase (`<tile>_class.tif`, uint8, con tabla de color y nodato 0) y el ráster de confianza (`<tile>_confidence.tif`).
4. Construir los mosaicos virtuales (VRT) de clase y de confianza para la versión.

## Limpieza espacial

Etapa final de la inferencia, aplicada al ráster de clase sin recurrir a un modelo estadístico (`cleanup_maps.py`, ejecutada automáticamente por `infer.py`; genera `maps_<version>_clean/` y conserva el ráster crudo):

1. Criba. Reasignar los componentes conexos menores de 12 píxeles al vecino mayoritario, con conectividad de 8 (GDAL/OGR, 2024). Elimina los píxeles aislados mal clasificados.
2. Agua en ladera. Reasignar los píxeles de clase Agua con pendiente mayor de 10° —atribuibles a sombra de ladera— a la clase de tierra no-agua más cercana, mediante transformada de distancia euclidiana. Conserva los cuerpos de agua planos.
3. Escribir cada tile de forma atómica y construir el VRT del mosaico resultante.

Los umbrales (tamaño mínimo de criba y pendiente) son parámetros configurables. El efecto medido sobre el mapa es la modificación de entre 3,9 % y 5,1 % de los píxeles por estado.

## Mosaico y publicación

1. Mosaicar la versión limpia a un único COG por estado (`_make_cog.py`; `gdal.Translate`, EPSG:6372, compresión ZSTD, nodato 0, vistas generales por vecino más cercano).
2. Ingerir el COG como asset de Google Earth Engine en `projects/lulcc-traceability-mx40/assets/cobiocom/<estado>/<estado>_lulc_<año>_class`, con política de piramidación por moda y valor nodato 0.
3. La aplicación Streamlit descubre los assets `<estado>/…_class` y los mosaica para su despliegue (procedimiento en `RESUMEN_subir_capas.md`).

## Validación independiente

1. Diseñar una muestra probabilística estratificada por la clase del mapa (Olofsson et al., 2014).
2. Interpretar cada punto a ciegas en Collect Earth Online, asignando la clase observada sin consultar la predicción del mapa.
3. Calcular la matriz de confusión ajustada por área y la exactitud de usuario y de productor con intervalos de confianza del 95 %.

Los polígonos de entrenamiento no se emplean en la validación. El paquete para los fotointérpretes está preparado en `validation/rf_v6_2026-11-30/`.

## Evaluación de un clasificador CNN no incorporado

Se evaluó una red neuronal convolucional de segmentación semántica (U-Net con atención CBAM; Ronneberger et al., 2015; Woo et al., 2018), entrenada con pseudo-etiquetas derivadas del RandomForest, con el objetivo de incorporar contexto espacial. No se incorporó a la metodología de producción por no superar al RandomForest en el criterio de adopción; el análisis y los resultados constan en `INFORME_RF_vs_CNN_limpieza.md`. El contexto espacial se atiende mediante la etapa de limpieza espacial.

## Referencias

Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32.

Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., et al. (2012). Sentinel-2: ESA's optical high-resolution mission for GMES operational services. Remote Sensing of Environment, 120, 25–36.

European Space Agency (2021). Copernicus Global Digital Elevation Model (GLO-30).

GDAL/OGR contributors (2024). GDAL/OGR Geospatial Data Abstraction software Library. Open Source Geospatial Foundation.

Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. Remote Sensing of Environment, 148, 42–57.

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.

Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography, 40(8), 913–929.

Ronneberger, O., Fischer, P., & Brox, T. (2015). U-Net: Convolutional networks for biomedical image segmentation. En MICCAI 2015, LNCS 9351, 234–241.

Woo, S., Park, J., Lee, J.-Y., & Kweon, I. S. (2018). CBAM: Convolutional block attention module. En ECCV 2018, 3–19.
