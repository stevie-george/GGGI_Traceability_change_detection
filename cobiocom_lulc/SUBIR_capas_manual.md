# Subida manual de las capas LULC v6 (limpias) a Google Earth Engine

Proyecto COBIOCOM LULC (GGGI México). Fecha: 2026-12-04. Vía: Code Editor de GEE (sin bucket propio; GEE gestiona el staging). Reemplaza la subida pendiente de `RESUMEN_subir_capas.md` con los COGs **limpios** (criba + agua-en-ladera) del modelo `manual_b3_v6`.

## Archivos a subir (solo la capa de clase; la app no usa la de confianza)

Carpeta: `cobiocom_lulc/plataforma/` (junction a `F:\Traceability\MX40\Data\Outputs\plataforma` — F: debe estar conectada para el selector de archivos).

Subido el 2026-12-04 con estos ids (se conservó el stem completo del archivo, con sufijo `_class_clean`):

| Estado | Archivo (COG limpio) | Tamaño | Asset id |
|---|---|---:|---|
| Jalisco | `jalisco_lulc_2025_manual_b3_v6_class_clean.tif` | ~147 MB | `projects/lulcc-traceability-mx40/assets/cobiocom/jalisco/jalisco_lulc_2025_manual_b3_v6_class_clean` |
| Michoacán | `michoacan_lulc_2025_manual_b3_v6_class_clean.tif` | ~103 MB | `projects/lulcc-traceability-mx40/assets/cobiocom/michoacan/michoacan_lulc_2025_manual_b3_v6_class_clean` |
| Colima | `colima_lulc_2025_manual_b3_v6_class_clean.tif` | ~11 MB | `projects/lulcc-traceability-mx40/assets/cobiocom/colima/colima_lulc_2025_manual_b3_v6_class_clean` |

La app ya reconoce este sufijo: `_discover_lulc_ids()` acepta `…_class` y `…_class_clean`, y cuando en una carpeta de estado coexisten ambos usa el `_clean`. El fallback `LULC_ASSETS` apunta a estos mismos ids.

## Ajustes de ingesta (obligatorios)

1. **Pyramiding policy = Mode** por banda. El valor es categórico (`class_id`): el default `Mean` corrompe los `class_id` en los overviews.
2. **No-data / masked value = 0.**
3. El asset id debe terminar en `_class` o `_class_clean`. La app descubre dinámicamente esos assets dentro de cada carpeta de estado bajo `cobiocom/`; un id con otro sufijo (p. ej. `_v2`) no aparece.
4. Cada capa va en la carpeta de su estado: `cobiocom/<estado>/…`, no directamente bajo `cobiocom/`.

## Pasos en el Code Editor (como se hizo)

1. Pestaña **Assets**. Carpetas `cobiocom/jalisco`, `cobiocom/michoacan` y `cobiocom/colima` (esta última creada con NEW → Folder).
2. **NEW → Image upload (GeoTIFF)** por estado; **Asset ID** de la tabla, **Pyramiding = Mode** y **No-data = 0**; esperar las tareas de ingesta (pestaña **Tasks**).

## Verificación

1. Abrir cada asset: la banda debe mostrar `class_id` en {1,2,3,4,5,6,8,10,12,13} con la tabla de color embebida; los overviews deben conservar esos valores (efecto de `Mode`).
2. La app descubre un asset nuevo en ≤ 1 h (caché de 1 h en `_lulc_image`), o de inmediato si se reinicia la app en Streamlit Cloud.

## Notas

1. **Assets crudos previos de Jalisco/Michoacán** (`…_lulc_2025_class`, sin limpieza y con piramidación `mean`): si siguen existiendo, la app los ignora porque en cada carpeta prefiere la versión `_class_clean`. Conviene borrarlos para dejar el árbol limpio, pero no afectan el despliegue.
2. El asset latente `jalisco_lulc_2025_class_v2` termina en `_v2`: la app lo ignora. Se puede dejar o borrar.
3. La capa de confianza (`_conf`) no la usa la app; no es necesario subirla.
4. El código reconoce el sufijo `_class_clean` en el descubrimiento dinámico y en el fallback explícito `LULC_ASSETS` (`modules/gee_analysis.py`), incluido Colima.
