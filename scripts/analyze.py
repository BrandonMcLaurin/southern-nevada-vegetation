"""Portfolio adaptation of the GIS 667 Southern Nevada vegetation workflow."""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

DENSE_THRESHOLD = 0.4


def calculate_ndvi(red, nir):
    """Calculate NDVI on floating-point reflectance, preserving invalid cells."""
    red = np.asarray(red, dtype=np.float32)
    nir = np.asarray(nir, dtype=np.float32)
    if red.shape != nir.shape:
        raise ValueError("Red and near-infrared bands must have the same shape.")
    denominator = nir + red
    values = np.full(red.shape, np.nan, dtype=np.float32)
    valid = np.isfinite(red) & np.isfinite(nir) & (denominator != 0)
    np.divide(nir - red, denominator, out=values, where=valid)
    return values.clip(-1, 1)


def summarize(values):
    usable = values[np.isfinite(values)]
    if not usable.size:
        return 0, np.nan, np.nan
    return int(usable.size), float(usable.mean()), float((usable >= DENSE_THRESHOLD).mean() * 100)


def rank_sites(sites, raster, red_band, nir_band, scale, offset, radius):
    import geopandas as gpd
    import rasterio
    from rasterio.mask import mask

    df = pd.read_csv(sites)
    if not {"name", "type", "lon", "lat"}.issubset(df.columns) or df.empty:
        raise ValueError("Sites CSV must have name,type,lon,lat columns and at least one row.")
    coords = df[["lon", "lat"]].apply(pd.to_numeric)
    if not np.isfinite(coords.to_numpy()).all() or not coords["lon"].between(-180, 180).all() or not coords["lat"].between(-90, 90).all():
        raise ValueError("Site longitude/latitude must be finite and in decimal degrees.")
    points = gpd.GeoDataFrame(df[["name", "type"]].copy(),
                              geometry=gpd.points_from_xy(coords["lon"], coords["lat"]),
                              crs="EPSG:4326").to_crs("EPSG:32611")
    zones = points.copy()
    zones.geometry = zones.geometry.buffer(radius)
    with rasterio.open(raster) as src:
        if src.crs is None:
            raise ValueError("Raster does not declare a CRS.")
        if red_band == nir_band or not all(1 <= b <= src.count for b in (red_band, nir_band)):
            raise ValueError("Select two different 1-based bands present in the GeoTIFF.")
        projected_zones = zones.to_crs(src.crs)
        rows = []
        for (_, site), geom in zip(zones.iterrows(), projected_zones.geometry):
            try:
                bands, _ = mask(src, [geom], crop=True, indexes=[red_band, nir_band], filled=False)
            except ValueError as exc:
                if "do not overlap" not in str(exc):
                    raise
                count, mean, dense = 0, np.nan, np.nan
            else:
                reflectance = bands.astype("float32").filled(np.nan) * scale + offset
                count, mean, dense = summarize(calculate_ndvi(*reflectance))
            rows.append({"name": site["name"], "type": site["type"], "valid_cells": count,
                         "mean_ndvi": mean, "pct_dense": dense})
    return pd.DataFrame(rows).sort_values("mean_ndvi", ascending=False, kind="stable")


def make_chart(summary, destination, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Patch

    data = summary.dropna(subset=["mean_ndvi"]).sort_values("mean_ndvi")
    fig, ax = plt.subplots(figsize=(10, max(3.3, len(data) * 0.45 + 1.4)))
    palette = {"community": "#27695b", "natural area": "#326b99"}
    labels = [str(n) for n in data["name"]]
    means = data["mean_ndvi"].tolist()
    ax.barh(labels, means, color=[palette.get(t, "#53666c") for t in data["type"]])
    ax.axvline(0, color="#2c3740", linewidth=0.8)
    ax.set_xlim(min(-0.04, min(means, default=0) - 0.12), max(0.04, max(means, default=0) + 0.12))
    ax.set_xlabel("Mean normalized difference vegetation index (NDVI)")
    ax.set_title(title, loc="left", weight="bold")
    if not data.empty:
        handles = [Patch(facecolor=color, label=kind.title())
                   for kind, color in palette.items() if kind in set(data["type"])]
        if handles:
            ax.legend(handles=handles, loc="lower right", frameon=False)
    ax.set_axisbelow(True)
    ax.grid(axis="x", alpha=0.20)
    ax.spines[["top", "right", "left"]].set_visible(False)
    for y, value in enumerate(means):
        gap = 0.014 if value >= 0 else -0.014
        ax.text(value + gap, y, f"{value:.3f}", va="center",
                ha="left" if value >= 0 else "right", fontsize=9)
    fig.tight_layout()
    fig.savefig(destination, dpi=160, bbox_inches="tight")
    plt.close(fig)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    inputs = p.add_mutually_exclusive_group(required=True)
    inputs.add_argument("--summary", type=Path, help="Regenerate a chart from a results CSV.")
    inputs.add_argument("--raster", type=Path, help="Run zonal analysis on a local multiband GeoTIFF.")
    p.add_argument("--sites", type=Path, help="Required with --raster.")
    p.add_argument("--out", type=Path, default=Path("output"))
    p.add_argument("--red-band", type=int, default=3, help="File band index, not Landsat band ID.")
    p.add_argument("--nir-band", type=int, default=4)
    p.add_argument("--scale", type=float, default=0.0001)
    p.add_argument("--offset", type=float, default=0.0)
    p.add_argument("--radius-m", type=float, default=3000)
    args = p.parse_args()
    if args.raster and (not args.sites or args.radius_m <= 0):
        p.error("--raster needs --sites and a positive --radius-m")
    args.out.mkdir(exist_ok=True, parents=True)
    if args.summary:
        summary = pd.read_csv(args.summary)
        title = "Mean NDVI across southern Nevada sites"
    else:
        summary = rank_sites(args.sites, args.raster, args.red_band, args.nir_band,
                             args.scale, args.offset, args.radius_m)
        summary.to_csv(args.out / "zone_ndvi_summary.csv", index=False)
        title = f"Mean NDVI within {args.radius_m / 1000:g} km of each site"
    make_chart(summary, args.out / "mean_ndvi_by_zone.png", title)
    print(f"Chart: {args.out / 'mean_ndvi_by_zone.png'}")


if __name__ == "__main__":
    main()
