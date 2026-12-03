"""cleanup_maps.py — limpieza ESPACIAL determinista del mapa RF (sin modelo), en PRODUCCIÓN.

Aplica las dos reglas validadas en el prototipo (prototype_cleanup.py) a TODOS los tiles de
una versión de mapa y ESCRIBE los _class.tif limpios (con su tabla de color) en una carpeta
hermana `maps_<version>_clean/`. No toca el mapa RF crudo (reversible) ni la confianza.

  A) criba (sieve): elimina manchas aisladas < min-size px y las reasigna al vecino
     mayoritario -> agave/aguacate suelto en urbano pasa a urbano; blob de aguacate en
     bosque pasa a bosque.
  B) agua en ladera: píxeles 'Agua' (12) con pendiente > slope-thr (sombras de montaña)
     se reasignan a la clase de tierra NO-agua más cercana. Lagos planos reales intactos.

Reanudable (omite tiles ya limpios salvo --overwrite). Guarda un VRT del mosaico limpio.

    run_producer.bat cleanup_maps.py --maps maps_colima_v6   --in-dir out_colima
    run_producer.bat cleanup_maps.py --maps maps_manual_b3_v6               # Jalisco (DEM en out/)
    run_producer.bat cleanup_maps.py --maps maps_michoacan_v6 --in-dir out_michoacan
    run_producer.bat cleanup_maps.py --maps maps_colima_v6 --tiles 06_r002c056 --overwrite

Salida: maps_<version>_clean/<tile>_class.tif  (+ class_mosaic.vrt)  y un resumen por tile.
"""
import argparse, sys, csv
from pathlib import Path
import numpy as np
import rasterio
from osgeo import gdal
from scipy.ndimage import distance_transform_edt
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

HERE = Path(__file__).resolve().parent
WATER = 12                                   # clase Agua (v6)
NAMES = {1:"Bosque templado",2:"Selva seca",3:"Matorral",4:"Pastizal",5:"Aguacate",
         6:"Agave",8:"Agric. protegida",10:"Urbano",12:"Agua",13:"Agricultura"}


def sieve(arr, valid, thr):
    """GDAL SieveFilter: reasigna componentes conexos < thr px al vecino mayoritario.
    Trabaja sobre un dataset MEM; 0 = nodata (fuera del AOI), no se toca."""
    drv = gdal.GetDriverByName("MEM")
    ds = drv.Create("", arr.shape[1], arr.shape[0], 1, gdal.GDT_Byte)
    b = ds.GetRasterBand(1); b.WriteArray(arr); b.SetNoDataValue(0)
    mds = drv.Create("", arr.shape[1], arr.shape[0], 1, gdal.GDT_Byte)
    mb = mds.GetRasterBand(1); mb.WriteArray(valid.astype("uint8"))
    gdal.SieveFilter(b, mb, b, threshold=thr, connectedness=8)
    return b.ReadAsArray()


def clean_tile(rf, slope, min_size, slope_thr):
    """Devuelve (cleaned, n_sieve, n_slope). slope puede ser None (sin DEM -> salta regla B)."""
    valid = rf > 0
    cleaned = sieve(rf.copy(), valid, min_size)
    cleaned[~valid] = 0
    n_sieve = int(((cleaned != rf) & valid).sum())

    n_slope = 0
    if slope is not None:
        flagged = (cleaned == WATER) & (slope > slope_thr) & valid
        src = (cleaned > 0) & (cleaned != WATER) & (~flagged)
        if flagged.any() and src.any():
            idx = distance_transform_edt(~src, return_distances=False, return_indices=True)
            nn = cleaned[tuple(idx)]
            before = cleaned.copy()
            cleaned[flagged] = nn[flagged]
            n_slope = int((cleaned != before).sum())
    return cleaned, n_sieve, n_slope


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--maps", required=True,
                    help="carpeta de mapas RF a limpiar, p.ej. maps_colima_v6 (o ruta)")
    ap.add_argument("--in-dir", default="out",
                    help="carpeta de tiles con el DEM por tile (banda 2 = pendiente). "
                         "Jalisco=out, Michoacán=out_michoacan, Colima=out_colima")
    ap.add_argument("--out", default=None,
                    help="carpeta de salida (default: <maps>_clean/)")
    ap.add_argument("--tiles", nargs="*", default=None, help="solo estos tiles (default: todos)")
    ap.add_argument("--min-size", type=int, default=12, help="umbral de criba en px (default 12)")
    ap.add_argument("--slope-thr", type=float, default=10.0,
                    help="pendiente (grados) para agua-en-ladera (default 10)")
    ap.add_argument("--overwrite", action="store_true", help="rehacer tiles ya limpios")
    a = ap.parse_args()

    maps = Path(a.maps) if Path(a.maps).is_absolute() else HERE / a.maps
    indir = Path(a.in_dir) if Path(a.in_dir).is_absolute() else HERE / a.in_dir
    out = Path(a.out) if a.out else maps.parent / f"{maps.name}_clean"
    if a.out and not Path(a.out).is_absolute(): out = HERE / a.out
    out.mkdir(parents=True, exist_ok=True)

    if a.tiles:
        srcs = [maps / f"{t}_class.tif" for t in a.tiles]
    else:
        srcs = sorted(maps.glob("*_class.tif"))
    if not srcs:
        raise SystemExit(f"ABORTA: no hay *_class.tif en {maps}")

    print(f"limpiando {len(srcs)} tiles | {maps.name} -> {out.name}/ | "
          f"criba<{a.min_size}px, agua>pend {a.slope_thr}° (DEM en {indir.name}/)")
    done = skip = nodem = 0
    tot_sieve = tot_slope = 0
    for i, cp in enumerate(srcs, 1):
        t = cp.name[:-10]                      # quita "_class.tif"
        outp = out / f"{t}_class.tif"
        if outp.exists() and not a.overwrite:
            skip += 1; continue
        if not cp.exists():
            print(f"  [{i}/{len(srcs)}] {t}: sin mapa RF, omito"); continue
        with rasterio.open(cp) as s:
            rf = s.read(1); cmap = s.colormap(1); prof = s.profile

        slope = None
        dp = indir / t / f"{t}_dem.tif"
        if dp.exists():
            with rasterio.open(dp) as d:
                slope = d.read(2).astype("float32")
        else:
            nodem += 1
            print(f"  [{i}/{len(srcs)}] {t}: sin dem.tif en {indir.name}/, solo criba")

        cleaned, n_sieve, n_slope = clean_tile(rf, slope, a.min_size, a.slope_thr)
        tot_sieve += n_sieve; tot_slope += n_slope
        tmp = outp.with_suffix(".tif.tmp")     # escritura atómica (F: puede parpadear)
        with rasterio.open(tmp, "w", **prof) as o:
            o.write(cleaned, 1); o.write_colormap(1, cmap)
        tmp.replace(outp)
        done += 1
        valid = int((rf > 0).sum())
        n_tot = n_sieve + n_slope
        print(f"  [{i}/{len(srcs)}] {t}: ok  {n_tot:,} px ({100*n_tot/max(valid,1):.2f}%) "
              f"| criba {n_sieve:,} | agua-ladera {n_slope:,}")

    # VRT del mosaico limpio
    try:
        fs = sorted(str(p) for p in out.glob("*_class.tif"))
        if fs:
            gdal.BuildVRT(str(out / "class_mosaic.vrt"), fs)
    except Exception as e:
        print(f"[aviso] no se armó el VRT ({e})")

    print(f"\n{done} limpiados | {skip} ya existían | {nodem} sin DEM (solo criba) -> {out}/")
    print(f"total: criba {tot_sieve:,} px | agua-ladera {tot_slope:,} px")


if __name__ == "__main__":
    main()
