"""prototype_cleanup.py — limpieza ESPACIAL determinista del mapa RF v6 (sin modelo).
Ataca directamente los 3 errores de contexto que importan:
  A) 'sieve' (criba): elimina manchas aisladas < min-size px y las reasigna al vecino
     mayoritario  -> agave/aguacate suelto dentro de urbano pasa a urbano; blob de
     aguacate dentro de bosque pasa a bosque.
  B) agua en ladera: píxeles 'Agua' con pendiente > slope-thr (sombras de montaña) se
     reasignan a la clase de tierra NO-agua más cercana.

Render: recorte enfocado (ventana con más cambios) RF | Limpio | Cambios, + histograma
antes/después y conteo de píxeles cambiados por regla.

    run_producer.bat prototype_cleanup.py --tiles r009c012 r006c011 r007c013
"""
import argparse, sys
from pathlib import Path
import numpy as np
import rasterio
from osgeo import gdal
from scipy.ndimage import distance_transform_edt
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
try: sys.stdout.reconfigure(encoding="utf-8")
except Exception: pass

HERE = Path(__file__).resolve().parent
RF = HERE / "maps_manual_b3_v6"
OUT = HERE / "out"                         # junction -> F: (features + dem por tile)
PNGDIR = HERE / "prototype_cleanup"
NAMES = {1:"Bosque templado",2:"Selva seca",3:"Matorral",4:"Pastizal",5:"Aguacate",
         6:"Agave",8:"Agric. protegida",10:"Urbano",12:"Agua",13:"Agricultura"}


def to_rgb(arr, cmap):
    rgb = np.full(arr.shape + (3,), 255, "uint8")
    for v, c in cmap.items():
        if v == 0:
            continue
        m = arr == v
        if m.any():
            rgb[m] = c[:3]
    return rgb


def sieve(arr, valid, thr):
    drv = gdal.GetDriverByName("MEM")
    ds = drv.Create("", arr.shape[1], arr.shape[0], 1, gdal.GDT_Byte)
    b = ds.GetRasterBand(1); b.WriteArray(arr); b.SetNoDataValue(0)
    mds = drv.Create("", arr.shape[1], arr.shape[0], 1, gdal.GDT_Byte)
    mb = mds.GetRasterBand(1); mb.WriteArray(valid.astype("uint8"))
    gdal.SieveFilter(b, mb, b, threshold=thr, connectedness=8)
    return b.ReadAsArray()


def best_crop(changed, size=400):
    H, W = changed.shape
    bs = 100
    gh, gw = H // bs, W // bs
    dens = changed[:gh * bs, :gw * bs].reshape(gh, bs, gw, bs).sum((1, 3))
    iy, ix = np.unravel_index(dens.argmax(), dens.shape)
    cy, cx = iy * bs + bs // 2, ix * bs + bs // 2
    y0 = min(max(cy - size // 2, 0), H - size); x0 = min(max(cx - size // 2, 0), W - size)
    return slice(y0, y0 + size), slice(x0, x0 + size)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--tiles", nargs="+", required=True)
    ap.add_argument("--min-size", type=int, default=12, help="umbral de criba (px)")
    ap.add_argument("--slope-thr", type=float, default=10.0, help="pendiente (grados) para agua-en-ladera")
    a = ap.parse_args()
    PNGDIR.mkdir(exist_ok=True)

    for t in a.tiles:
        cp = RF / f"{t}_class.tif"
        if not cp.exists():
            print(f"  {t}: sin mapa RF, omito"); continue
        with rasterio.open(cp) as s:
            rf = s.read(1); cmap = s.colormap(1)
        valid = rf > 0
        cleaned = rf.copy()

        # A) criba
        cleaned = sieve(cleaned, valid, a.min_size)
        cleaned[~valid] = 0
        n_sieve = int(((cleaned != rf) & valid).sum())

        # B) agua en ladera
        n_slope = 0
        dp = OUT / t / f"{t}_dem.tif"
        if dp.exists():
            with rasterio.open(dp) as d:
                slope = d.read(2).astype("float32")
            flagged = (cleaned == 12) & (slope > a.slope_thr) & valid
            src = (cleaned > 0) & (cleaned != 12) & (~flagged)
            if flagged.any() and src.any():
                idx = distance_transform_edt(~src, return_distances=False, return_indices=True)
                nn = cleaned[tuple(idx)]
                before = cleaned.copy()
                cleaned[flagged] = nn[flagged]
                n_slope = int((cleaned != before).sum())
        else:
            print(f"  {t}: sin dem.tif (¿F: desconectado?), salto regla de pendiente")

        changed = (cleaned != rf) & valid
        n_tot = int(changed.sum())

        # stats
        print(f"\n[{t}] cambios: {n_tot:,} px ({100*n_tot/max(valid.sum(),1):.2f}% válido) "
              f"| criba {n_sieve:,} | agua-ladera {n_slope:,}")
        hb = np.bincount(rf[valid], minlength=256); ha = np.bincount(cleaned[valid], minlength=256)
        tb = hb[list(NAMES)].sum()
        print(f"  {'clase':<18}{'antes%':>8}{'desp%':>8}{'Δpp':>8}")
        for c in NAMES:
            pb, pa = 100*hb[c]/tb, 100*ha[c]/tb
            if abs(pa-pb) >= 0.2 or pb >= 1:
                print(f"  {NAMES[c]:<18}{pb:>7.2f}%{pa:>7.2f}%{pa-pb:>+7.2f}")

        # render recorte enfocado
        sy, sx = best_crop(changed)
        rf_c, cl_c = rf[sy, sx], cleaned[sy, sx]
        diff = to_rgb(cl_c, cmap).copy()
        dm = (rf_c != cl_c) & (rf_c > 0)
        diff[dm] = (255, 0, 0)                       # cambios en rojo
        fig, ax = plt.subplots(1, 3, figsize=(12, 4.3))
        for axi, img, ttl in zip(ax, [to_rgb(rf_c, cmap), to_rgb(cl_c, cmap), diff],
                                 [f"{t}  RF v6", "Limpio (criba + pendiente)", f"Cambios ({n_tot:,} px)"]):
            axi.imshow(img, interpolation="nearest"); axi.set_title(ttl, fontsize=10); axi.axis("off")
        fig.tight_layout()
        out_png = PNGDIR / f"{t}_cleanup.png"
        fig.savefig(out_png, dpi=130, bbox_inches="tight"); plt.close(fig)
        print(f"  -> {out_png}")


if __name__ == "__main__":
    main()
