# Comparación de RandomForest y una CNN de segmentación para la clasificación de cobertura y uso del suelo, con post-proceso espacial determinista

Proyecto COBIOCOM LULC (GGGI México). Modelo de producción: RandomForest `manual_b3_v6`. Fecha: 2026-12-03. Ámbito del experimento: Jalisco (266 tiles), con verificación de la etapa de post-proceso en Michoacán (194) y Colima (27).

## Problema

La clasificación por píxel con RandomForest (RF; Breiman, 2001) sobre compuestos Sentinel-2 presenta errores de contexto espacial que un clasificador por píxel no puede resolver porque no modela la vecindad: componentes conexos pequeños mal etiquetados ("sal y pimienta"), plantaciones (aguacate, agave) asignadas fuera de su contexto, y píxeles de clase Agua en sombras de ladera. La metodología del proyecto previó una segunda etapa de segmentación semántica con una red neuronal convolucional (CNN) para incorporar contexto espacial, con la condición explícita de adoptarla solo ante una mejora medible sobre el RF. Procede decidir, con evidencia cuantitativa, si la CNN cumple ese criterio y, en caso contrario, qué método de post-proceso adoptar.

## Objetivo

Determinar si una CNN de segmentación (U-Net con atención CBAM; Ronneberger et al., 2015; Woo et al., 2018), entrenada con pseudo-etiquetas derivadas del RF, mejora al RF v6 como mapa de producción bajo el criterio de adopción de la metodología —adoptar la CNN únicamente si supera al RF en exactitud frente a verdad-terreno independiente (Olofsson et al., 2014)— y, de no cumplirse, cuantificar una alternativa de post-proceso determinista y su efecto sobre el mapa.

## Diseño experimental

Se comparan tres productos sobre el mismo sustrato de predicción (266 tiles de Jalisco, 10 m de resolución, 1 104 919 435 píxeles válidos): (a) RF v6 sin post-proceso, (b) CNN, y (c) RF v6 con limpieza espacial determinista.

No se dispone todavía de una muestra de verdad-terreno independiente; el ejercicio de interpretación por fotointérpretes bajo el diseño de Olofsson et al. (2014) está en preparación. Las métricas se definen en consecuencia: para el RF, la exactitud se estima por validación cruzada con bloqueo espacial (GroupKFold por tile; Roberts et al., 2017), que impide la fuga espacial entre entrenamiento y validación. Para la CNN, se evalúan la distribución de clases wall-to-wall y la concordancia por píxel con el mapa RF, que es su objetivo de entrenamiento: un modelo que aprende correctamente de pseudo-etiquetas del RF debe reproducirlas con alta fidelidad, por lo que una distribución incompatible con el territorio o una concordancia baja indican una solución degenerada (Buda et al., 2018). Para la limpieza, se cuantifican la proporción de píxeles modificados y el cambio por clase, en puntos porcentuales, en los tres estados.

El criterio de decisión es el de la metodología: la CNN se adopta solo si supera al RF. Si no reproduce siquiera su objetivo de entrenamiento, no procede someterla al ejercicio de verdad-terreno y se descarta.

## Métodos

Datos de entrada. Compuestos Sentinel-2 bi-estacionales de las temporadas húmeda y seca (Drusch et al., 2012), a 10 m, con índices espectrales (NDVI, NDRE, NDMI, MNDWI, BSI, EVI y sus diferencias estacionales) y con elevación y pendiente del Copernicus DEM GLO-30 (ESA, 2021), para 36 predictores por píxel.

RandomForest v6. Entrenamiento con 400 000 píxeles balanceados (40 000 por clase), 36 predictores, 235 tiles y 10 clases agrupadas. Validación cruzada GroupKFold espacial por identificador de tile (k = 5), de modo que cada pliegue se evalúa en tiles no vistos durante el entrenamiento. Implementación en scikit-learn (Pedregosa et al., 2011).

CNN. Arquitectura U-Net con módulos de atención CBAM y profundidad 3, limitada por 4 GB de memoria de GPU. Las etiquetas densas se construyen por fusión: anclas de fotointérpretes donde existen y pseudo-etiquetas del RF con probabilidad mayor o igual a 0,6 en el resto; los píxeles de baja confianza se marcan como ignorados en la función de pérdida. Partición train/val por tiles, precisión mixta e inferencia wall-to-wall sobre los 266 tiles.

Limpieza espacial determinista. Dos reglas aplicadas al ráster de clase del RF, sin modelo estadístico: criba (sieve), que reasigna los componentes conexos menores de 12 píxeles al vecino mayoritario con conectividad de 8 (GDAL/OGR, 2024); y reasignación de los píxeles de clase Agua con pendiente mayor de 10° —atribuibles a sombra de ladera— a la clase de tierra no-agua más cercana mediante transformada de distancia euclidiana. El procedimiento no modifica el ráster crudo, por lo que es reversible, y se ejecuta como paso final de la inferencia.

Cálculo de métricas. Histogramas globales de clase por producto; concordancia por píxel entre RF y CNN sobre los tiles comunes; y diferencias de distribución entre el mapa crudo y el limpio por estado.

## Resultados

El RF v6 obtiene una exactitud global out-of-fold de 0,776 y un F1 macro de 0,778 bajo validación con bloqueo espacial (Tabla 1).

Tabla 1. Exactitud por clase del RF v6 (out-of-fold, GroupKFold espacial k = 5; soporte 40 000 px/clase).

| Clase | Precisión | Recall | F1 |
|---|---:|---:|---:|
| Bosque templado | 0,831 | 0,831 | 0,831 |
| Selva seca | 0,786 | 0,849 | 0,816 |
| Matorral | 0,756 | 0,786 | 0,771 |
| Pastizal | 0,634 | 0,606 | 0,620 |
| Aguacate | 0,830 | 0,809 | 0,819 |
| Agave | 0,686 | 0,712 | 0,699 |
| Agricultura protegida | 0,950 | 0,762 | 0,846 |
| Urbano | 0,844 | 0,858 | 0,851 |
| Agua | 0,939 | 0,865 | 0,900 |
| Agricultura | 0,583 | 0,684 | 0,630 |
| Global | 0,784 | 0,776 | 0,778 |

La concordancia por píxel entre la CNN y el RF, su objetivo de entrenamiento, es de 39,1% (431 908 776 de 1 104 919 435 px). La distribución de clases de la CNN difiere de la del RF tanto en clases mayoritarias como minoritarias (Tabla 2): Matorral alcanza 42,97% frente a 7,65%, y Agricultura protegida 10,42% frente a 0,50%, mientras Pastizal (1,78% frente a 17,63%), Agricultura (1,28% frente a 13,89%) y Selva seca (5,37% frente a 20,43%) quedan subrepresentadas.

Tabla 2. Distribución de clases sobre los 266 tiles de Jalisco (1 104 919 435 px válidos); cociente CNN/RF.

| Clase | RF v6 (%) | CNN (%) | CNN/RF |
|---|---:|---:|---:|
| Bosque templado | 20,57 | 16,44 | 0,80 |
| Selva seca | 20,43 | 5,37 | 0,26 |
| Matorral | 7,65 | 42,97 | 5,62 |
| Pastizal | 17,63 | 1,78 | 0,10 |
| Aguacate | 4,35 | 2,80 | 0,64 |
| Agave | 6,33 | 5,38 | 0,85 |
| Agricultura protegida | 0,50 | 10,42 | 20,84 |
| Urbano | 3,50 | 1,73 | 0,49 |
| Agua | 5,15 | 11,84 | 2,30 |
| Agricultura | 13,89 | 1,28 | 0,09 |

La limpieza espacial determinista modifica una proporción pequeña y consistente de píxeles en los tres estados, con disminución de las clases de plantación y de agua y aumento leve de las clases naturales circundantes (Tabla 3).

Tabla 3. Efecto de la limpieza (crudo → limpio) por estado.

| Estado | px válidos | % modificado | Δ Aguacate (pp) | Δ Agave (pp) | Δ Agua (pp) |
|---|---:|---:|---:|---:|---:|
| Jalisco | 1 104 919 435 | 5,10 | −0,49 | −0,39 | −0,33 |
| Michoacán | 775 170 511 | 4,74 | −0,08 | −0,38 | −0,46 |
| Colima | 107 695 843 | 3,92 | −0,38 | −0,30 | −0,77 |

## Conclusiones

La CNN no reproduce su objetivo de entrenamiento —concordancia por píxel de 39,1%— y produce una distribución de clases incompatible con el conocimiento del territorio, con Matorral en 42,97% del área frente a 7,65% estimado por el RF y con subrepresentación de Pastizal, Agricultura y Selva seca. Este patrón corresponde a una solución degenerada con colapso hacia un subconjunto de clases, compatible con el desbalance de clases en problemas de segmentación (Buda et al., 2018). La CNN no satisface el criterio de adopción de la metodología y se descarta como producto de producción; no se somete al ejercicio de verdad-terreno. Las causas probables son la ponderación de clases en la función de pérdida, la densidad de las pseudo-etiquetas y la capacidad de la red limitada por la memoria de GPU disponible; una revisión requeriría corregir estos tres factores y reentrenar en hardware de mayor memoria, y mantendría la condición de superar al RF para su adopción.

El RF v6 presenta una exactitud de 0,776 (F1 macro 0,778) bajo validación con bloqueo espacial y una distribución de clases coherente con el territorio. La limpieza espacial determinista modifica entre 3,9% y 5,1% de los píxeles en la dirección esperada, es reproducible y no requiere etiquetas ni GPU. Se adopta como producto de producción la combinación de RF v6 y limpieza determinista, y la validación independiente (Olofsson et al., 2014) se aplicará a ese producto.

## Referencias

Breiman, L. (2001). Random forests. Machine Learning, 45(1), 5–32.

Buda, M., Maki, A., & Mazurowski, M. A. (2018). A systematic study of the class imbalance problem in convolutional neural networks. Neural Networks, 106, 249–259.

Drusch, M., Del Bello, U., Carlier, S., Colin, O., Fernandez, V., Gascon, F., et al. (2012). Sentinel-2: ESA's optical high-resolution mission for GMES operational services. Remote Sensing of Environment, 120, 25–36.

European Space Agency (2021). Copernicus Global Digital Elevation Model (GLO-30).

GDAL/OGR contributors (2024). GDAL/OGR Geospatial Data Abstraction software Library. Open Source Geospatial Foundation.

Olofsson, P., Foody, G. M., Herold, M., Stehman, S. V., Woodcock, C. E., & Wulder, M. A. (2014). Good practices for estimating area and assessing accuracy of land change. Remote Sensing of Environment, 148, 42–57.

Pedregosa, F., Varoquaux, G., Gramfort, A., Michel, V., Thirion, B., Grisel, O., et al. (2011). Scikit-learn: Machine learning in Python. Journal of Machine Learning Research, 12, 2825–2830.

Roberts, D. R., Bahn, V., Ciuti, S., Boyce, M. S., Elith, J., Guillera-Arroita, G., et al. (2017). Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. Ecography, 40(8), 913–929.

Ronneberger, O., Fischer, P., & Brox, T. (2015). U-Net: Convolutional networks for biomedical image segmentation. En MICCAI 2015, LNCS 9351, 234–241.

Woo, S., Park, J., Lee, J.-Y., & Kweon, I. S. (2018). CBAM: Convolutional block attention module. En ECCV 2018, 3–19.
