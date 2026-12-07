# Input data and full rerun

The original study used a course-prepared four-band Landsat 9 surface-reflectance GeoTIFF, dated July 8, 2024, with blue, green, red and near-infrared bands. The raster is 90 m and uses EPSG:32611. Its red and near-infrared bands are at **file positions 3 and 4** (Landsat band descriptions SR_B4 and SR_B5). Its stored reflectance is multiplied by 10,000. The input files are intentionally not included; the published chart and summary work without them.

- For related source imagery, see [USGS Landsat Surface Reflectance](https://www.usgs.gov/landsat-missions/landsat-surface-reflectance). Credit: Landsat imagery courtesy of the U.S. Geological Survey, as processed for the course.
- Exact reproduction requires the original preprocessed raster and site centers. A new USGS download or a separately assembled site list can produce different values. Confirm the band indices, NoData metadata, reflectance scale and offset on your own inputs; the defaults are for this course raster only.
- The local sites CSV should have `name,type,lon,lat` headers and WGS 84 decimal-degree coordinates. Use `community` and `natural area` as the `type` values to match the chart categories. The default UTM zone is intended for southern Nevada.

From the repository root, after installing dependencies:

```sh
python scripts/analyze.py --sites data/nv_sites.csv --raster data/landsat9_las_vegas_20240708.tif --red-band 3 --nir-band 4 --scale 0.0001 --offset 0
```

The command writes the ranked summary CSV and chart to `output/`. The original choropleth in the repository is a static export from the class notebook, not an output of this command.
