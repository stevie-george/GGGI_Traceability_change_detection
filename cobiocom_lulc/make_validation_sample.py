"""make_validation_sample.py — muestra de validación INDEPENDIENTE (buenas prácticas
Olofsson et al. 2014) para comparar RF v6 vs CNN contra interpretación de consultores
(a ciegas, en Collect Earth).  NO evalúa un modelo contra el otro: ambos se puntúan
contra la MISMA verdad de campo interpretada.

Dos estratos complementarios:
  (a) 'area'     : por CLASE del mapa RF v6, asignación proporcional al área con piso
                   mínimo por clase (clases raras: agave, aguacate, urbano, agua).
  (b) 'disagree' : píxeles donde RF ≠ CNN (ahí el contexto decide quién acierta;
                   captura agave/aguacate fuera de sitio, agua en sombra de ladera).
                   Se guardan rf_class y cnn_class para analizar las confusiones.

Muestreo estratificado aleatorio exacto, sin cargar el mosaico completo: dos barridas
por tile (las clasificaciones uint8 son chicas) + reservoir por llaves aleatorias.
Para cada estrato se guarda N_h (población) y n_h (muestra) -> permite estimadores
ajustados por área con IC 95% (Olofsson) y prueba de McNemar en los desacuerdos.

Salida (pequeña, no bulky): validation/<fecha>/
  - sample_points.gpkg   (puntos con rf_class, cnn_class, estrato, peso de diseño)
  - ceo_plots.csv        (PLOTID,LON,LAT para Collect Earth Online)
  - design_summary.txt    (asignación, N_h/n_h, matriz de confusión RF↔CNN del estrato)

    run_producer.bat make_validation_sample.py --n-area 600 --floor 50 --n-disagree 200
"""
import argparse
import csv
import json
from collections import defaultdict
from datetime import date
from pathlib import Path

import numpy as np
import rasterio
import geopandas as gpd
from shapely.geometry import Point

HERE = Path(__file__).resolve().parent
RF_DIR = HERE / "maps_manual_b3_v6"
CNN_DIR = HERE / "maps_cnn"

# Clases agrupadas v6 (ids presentes) y nombres (consistentes con la plataforma).
CLASS_NAMES = {1: "Bosque templado", 2: "Selva seca", 3: "Matorral", 4: "Pastizal",
               5: "Aguacate", 6: "Agave", 8: "Agricultura protegida", 10: "Urbano",
               12: "Agua", 13: "Agricultura"}
CLASSES = sorted(CLASS_NAMES)


def tiles_in_both():
    rf = {p.name[:-len("_class.tif")] for p in RF_DIR.glob("*_class.tif")}
    cnn = {p.name[:-len("_class.tif")] for p in CNN_DIR.glob("*_class.tif")}
    both = sorted(rf & cnn)
    return both, sorted(rf - cnn), sorted(cnn - rf)


def read_pair(t):
    with rasterio.open(RF_DIR / f"{t}_class.tif") as r:
        rf = r.read(1); tr, crs = r.transform, r.crs
    with rasterio.open(CNN_DIR / f"{t}_class.tif") as c:
        cn = c.read(1)
    if cn.shape != rf.shape:
        return None
    return rf, cn, tr, crs


class TopK:
    """Reservoir uniforme por llaves aleatorias: conserva una muestra EXACTA de tamaño k
    sin reemplazo de un flujo de candidatos (mantiene las k llaves mayores)."""
    def __init__(self, k, rng):
        self.k = int(k); self.rng = rng
        self.key = np.empty(0, "float64")
        self.ti = np.empty(0, "int32"); self.row = np.empty(0, "int32")
        self.col = np.empty(0, "int32"); self.rf = np.empty(0, "uint8"); self.cn = np.empty(0, "uint8")
        self.N = 0                                   # población total vista (N_h)

    def add(self, ti, rows, cols, rfv, cnv):
        n = rows.size
        if n == 0 or self.k == 0:
            self.N += n; return
        self.N += n
        keys = self.rng.random(n)
        self.key = np.concatenate([self.key, keys])
        self.ti = np.concatenate([self.ti, np.full(n, ti, "int32")])
        self.row = np.concatenate([self.row, rows.astype("int32")])
        self.col = np.concatenate([self.col, cols.astype("int32")])
        self.rf = np.concatenate([self.rf, rfv.astype("uint8")])
        self.cn = np.concatenate([self.cn, cnv.astype("uint8")])
        if self.key.size > self.k:
            keep = np.argpartition(self.key, self.key.size - self.k)[self.key.size - self.k:]
            self.key, self.ti, self.row, self.col, self.rf, self.cn = (
                self.key[keep], self.ti[keep], self.row[keep], self.col[keep], self.rf[keep], self.cn[keep])


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n-area", type=int, default=600, help="muestra total del estrato por clase RF")
    ap.add_argument("--floor", type=int, default=50, help="piso mínimo de muestra por clase")
    ap.add_argument("--n-disagree", type=int, default=200, help="muestra del estrato de desacuerdo RF≠CNN")
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--tiles", nargs="*", default=None, help="subconjunto de tiles (default: todos)")
    ap.add_argument("--out-dir", default=None, help="carpeta de salida (default validation/<fecha>)")
    a = ap.parse_args()
    try:                                   # consola cp1252 (Windows) no encodea ≠ / acentos
        import sys
        sys.stdout.reconfigure(encoding="utf-8")
    except Exception:
        pass
    rng = np.random.default_rng(a.seed)

    both, rf_only, cnn_only = tiles_in_both()
    if a.tiles:
        both = [t for t in both if t in set(a.tiles)]
    if not both:
        raise SystemExit("no hay tiles con RF y CNN a la vez")
    print(f"{len(both)} tiles con RF+CNN  (solo RF: {len(rf_only)}, solo CNN: {len(cnn_only)})", flush=True)

    # ---- Barrida 1: conteos por clase RF (área), total de desacuerdo, confusión RF↔CNN ----
    area_counts = {c: 0 for c in CLASSES}
    disagree_total = 0
    confusion = defaultdict(int)                      # (rf,cnn) -> px  (solo rf!=cnn)
    transforms = {}
    for i, t in enumerate(both, 1):
        pr = read_pair(t)
        if pr is None:
            print(f"  {t}: RF/CNN no alinean, omito"); continue
        rf, cn, tr, crs = pr
        transforms[t] = (tr, crs)
        valid = (rf > 0) & (cn > 0)
        for c in CLASSES:
            area_counts[c] += int(((rf == c) & valid).sum())
        dis = valid & (rf != cn)
        disagree_total += int(dis.sum())
        rr, cc = rf[dis], cn[dis]
        for a_id, b_id in zip(rr.tolist(), cc.tolist()):
            confusion[(a_id, b_id)] += 1
        if i % 40 == 0:
            print(f"  barrida1 {i}/{len(both)}", flush=True)

    total_valid = sum(area_counts.values())
    if total_valid == 0:
        raise SystemExit("0 píxeles válidos — ¿faltan los mapas?")

    # ---- Asignación del estrato 'area': proporcional al área, con piso, sin exceder disponible ----
    alloc = {}
    for c in CLASSES:
        raw = a.n_area * area_counts[c] / total_valid
        alloc[c] = int(min(area_counts[c], max(a.floor if area_counts[c] > 0 else 0, round(raw))))
    n_area_final = sum(alloc.values())

    # ---- Barrida 2: muestreo por reservoir ----
    res_area = {c: TopK(alloc[c], rng) for c in CLASSES}
    res_dis = TopK(min(a.n_disagree, disagree_total), rng)
    ti_of = {t: k for k, t in enumerate(both)}
    for i, t in enumerate(both, 1):
        if t not in transforms:
            continue
        rf, cn, _, _ = read_pair(t)
        valid = (rf > 0) & (cn > 0)
        for c in CLASSES:
            m = (rf == c) & valid
            rows, cols = np.nonzero(m)
            if rows.size:
                res_area[c].add(ti_of[t], rows, cols, rf[m], cn[m])
        dm = valid & (rf != cn)
        rows, cols = np.nonzero(dm)
        if rows.size:
            res_dis.add(ti_of[t], rows, cols, rf[dm], cn[dm])
        if i % 40 == 0:
            print(f"  barrida2 {i}/{len(both)}", flush=True)

    # ---- Construir puntos (centro de píxel -> coords -> lon/lat) ----
    recs = []

    def emit(res, stratum, rf_class_fixed=None):
        for j in range(res.key.size):
            t = both[res.ti[j]]
            tr, crs = transforms[t]
            x, y = tr * (int(res.col[j]) + 0.5, int(res.row[j]) + 0.5)
            rf_c = int(res.rf[j]); cn_c = int(res.cn[j])
            recs.append({"stratum": stratum, "tile": t, "row": int(res.row[j]), "col": int(res.col[j]),
                         "x6372": float(x), "y6372": float(y), "crs": str(crs),
                         "rf_class": rf_c, "rf_name": CLASS_NAMES.get(rf_c, str(rf_c)),
                         "cnn_class": cn_c, "cnn_name": CLASS_NAMES.get(cn_c, str(cn_c)),
                         "pop_N": res.N, "samp_n": res.key.size})      # N_h/n_h (OGR ignora mayúsc.)

    for c in CLASSES:
        emit(res_area[c], f"area_{c}")
    emit(res_dis, "disagree")

    if not recs:
        raise SystemExit("no se seleccionó ningún punto")

    # Asumimos un solo CRS proyectado (todos los tiles comparten malla). Reproyectar a 4326.
    crs0 = recs[0]["crs"]
    gdf = gpd.GeoDataFrame(recs, geometry=[Point(r["x6372"], r["y6372"]) for r in recs], crs=crs0)
    gdf = gdf.to_crs(4326)
    gdf["lon"] = gdf.geometry.x.round(6)
    gdf["lat"] = gdf.geometry.y.round(6)
    gdf = gdf.sample(frac=1.0, random_state=a.seed).reset_index(drop=True)   # mezclar para interpretación ciega
    gdf.insert(0, "plotid", range(1, len(gdf) + 1))

    out_dir = Path(a.out_dir) if a.out_dir else (HERE / "validation" / date.today().isoformat())
    out_dir.mkdir(parents=True, exist_ok=True)
    gpkg = out_dir / "sample_points.gpkg"
    gdf.drop(columns=["crs"]).to_file(gpkg, layer="validation", driver="GPKG")
    # CSV para Collect Earth Online (PLOTID, LON, LAT)
    with open(out_dir / "ceo_plots.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f); w.writerow(["PLOTID", "LON", "LAT"])
        for _, r in gdf.iterrows():
            w.writerow([int(r["plotid"]), r["lon"], r["lat"]])

    # ---- Resumen del diseño ----
    key_conf = [(6, 10), (5, 10), (5, 1), (5, 2), (12, 1), (12, 2), (12, 3)]  # agave/aguacate→urbano/bosque, agua→veg(sombra)
    lines = []
    lines.append(f"MUESTRA DE VALIDACIÓN (Olofsson)  —  {date.today().isoformat()}")
    lines.append(f"semilla={a.seed}  tiles={len(both)}  píxeles válidos={total_valid:,}")
    lines.append("")
    lines.append(f"{'clase':<22}{'área_px':>14}{'%área':>8}{'n asignado':>12}")
    for c in CLASSES:
        pct = 100 * area_counts[c] / total_valid
        lines.append(f"{CLASS_NAMES[c]:<22}{area_counts[c]:>14,}{pct:>7.2f}%{alloc[c]:>12}")
    lines.append(f"{'TOTAL área':<22}{total_valid:>14,}{'':>8}{n_area_final:>12}")
    lines.append("")
    lines.append(f"estrato desacuerdo RF≠CNN: N={disagree_total:,} px  "
                 f"({100*disagree_total/total_valid:.2f}% del área)  n={res_dis.key.size}")
    lines.append(f"TOTAL puntos a interpretar: {len(gdf)}")
    lines.append("")
    lines.append("Confusiones clave RF→CNN (dónde difieren; la verdad decidirá):")
    lines.append(f"  {'RF':<22}{'CNN':<22}{'px desacuerdo':>14}")
    for rf_c, cn_c in key_conf:
        lines.append(f"  {CLASS_NAMES.get(rf_c,rf_c):<22}{CLASS_NAMES.get(cn_c,cn_c):<22}{confusion.get((rf_c,cn_c),0):>14,}")
    lines.append("")
    lines.append("Top 15 confusiones RF→CNN por volumen:")
    for (rf_c, cn_c), n in sorted(confusion.items(), key=lambda kv: -kv[1])[:15]:
        lines.append(f"  {CLASS_NAMES.get(rf_c,rf_c):<22}{CLASS_NAMES.get(cn_c,cn_c):<22}{n:>14,}")
    summ = "\n".join(lines)
    (out_dir / "design_summary.txt").write_text(summ, encoding="utf-8")
    # pesos de diseño para estimadores ajustados por área
    weights = {s: {"N_h": int(g["pop_N"].iloc[0]), "n_h": int(len(g))}
               for s, g in gdf.groupby("stratum")}
    (out_dir / "design_weights.json").write_text(json.dumps(weights, indent=2), encoding="utf-8")

    print("\n" + summ)
    print(f"\n-> {out_dir}\\  (sample_points.gpkg, ceo_plots.csv, design_summary.txt, design_weights.json)")


if __name__ == "__main__":
    main()
