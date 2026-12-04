# Cuestionario y libro de códigos — Validación LULC RF v6

Proyecto COBIOCOM LULC (GGGI México). Paquete: `validation/rf_v6_2026-11-30/`. Última actualización: 2026-12-03. Define las preguntas de Collect Earth Online, sus opciones codificadas y las reglas de visibilidad. La versión legible por máquina está en `ceo_survey_codebook.csv`.

El cuestionario tiene dos módulos. El módulo de cobertura se responde en todos los puntos. El módulo de perturbación aparece solo cuando el plot era vegetación natural al inicio de la ventana de observación (2020–2025), y registra remoción, deforestación y degradación con su agente, destino, año y severidad. Una fila por `PLOTID`.

## Módulo de cobertura (todos los puntos)

| Campo | Pregunta | Tipo | Obligatorio | Códigos |
|---|---|---|---|---|
| clase | Clase dominante observada en el plot | opción única | sí | 1 Bosque templado; 2 Selva seca; 3 Matorral; 4 Pastizal; 5 Aguacate; 6 Agave; 8 Agricultura protegida; 10 Urbano; 12 Agua; 13 Agricultura |
| confianza | Confianza en la clase asignada | opción única | sí | 3 Alta; 2 Media; 1 Baja |
| clase_2 | Segunda clase más probable (mezcla o borde) | opción única | no (aparece si confianza ≠ Alta) | mismos códigos que `clase`; 0 Ninguna |
| calidad_img | Calidad de la mejor imagen de referencia disponible | opción única | sí | 3 Buena; 2 Regular; 1 Mala |

## Módulo de perturbación (solo vegetación natural al inicio de la ventana)

| Campo | Pregunta | Tipo | Obligatorio | Regla | Códigos |
|---|---|---|---|---|---|
| veg_natural_inicio | ¿El plot era vegetación natural (bosque templado, selva seca o matorral) al inicio de la ventana (2020)? | opción única | sí | — | 1 Sí; 0 No |
| perturbacion | ¿Se observa perturbación de esa vegetación natural entre 2020 y 2025? | opción única | sí si veg_natural_inicio = 1 | visible si veg_natural_inicio = 1 | 0 No; 1 Deforestación (remoción total / cambio de uso); 2 Degradación (pérdida parcial sin cambio de uso) |
| agente | Agente de la perturbación (una o varias) | opción múltiple | sí si perturbacion ∈ {1,2} | visible si perturbacion ∈ {1,2} | F Incendio; L Tala; A Expansión agrícola o de plantación; U Asentamiento / infraestructura; O Otro |
| destino | Clase a la que se convirtió el plot tras la remoción | opción única | sí si perturbacion = 1 | visible si perturbacion = 1 | 4 Pastizal; 5 Aguacate; 6 Agave; 8 Agricultura protegida; 10 Urbano; 12 Agua; 13 Agricultura |
| severidad | Severidad de la degradación | opción única | sí si perturbacion = 2 | visible si perturbacion = 2 | 1 Leve; 2 Moderada; 3 Severa |
| anio_perturbacion | Año en que la perturbación aparece por primera vez | opción única | sí si perturbacion ∈ {1,2} | visible si perturbacion ∈ {1,2} | 2020; 2021; 2022; 2023; 2024; 2025; -1 Antes de 2020; 0 No determinable |
| notas | Observaciones | texto libre | no | — | — |

## Reglas de codificación

1. `clase` admite un solo valor; la clase dominante del plot.
2. `clase_2` se usa solo en mezclas o bordes; `0 Ninguna` cuando no aplica.
3. `veg_natural_inicio` se juzga sobre la cobertura al inicio de la ventana, no sobre la clase actual: un plot hoy agrícola que en 2020 era selva se codifica `1` y activa el módulo de perturbación con `perturbacion = 1` y `destino = 13`.
4. `agente` es la única pregunta de opción múltiple; en la exportación se separan los códigos con `;` o en columnas indicadoras, según la configuración de Collect Earth Online.
5. `perturbacion = 0` deja vacíos `agente`, `destino`, `severidad` y `anio_perturbacion`.
6. Un punto con `calidad_img = 1 Mala` se marca para revisión; no se fuerza la clase.

## Salida esperada

Exportación de Collect Earth Online con una fila por `PLOTID` y las columnas: `PLOTID, clase, confianza, clase_2, calidad_img, veg_natural_inicio, perturbacion, agente, destino, severidad, anio_perturbacion, notas`. Con esa tabla y `design_weights.json` se calcula la matriz de confusión ajustada por área y la incidencia de perturbación por estrato.
