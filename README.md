# Mapping vegetation across southern Nevada

**Brandon McLaurin · GIS graduate coursework · Python, GeoPandas, Rasterio, Matplotlib**

Which of 12 southern Nevada sites had the strongest vegetation signal in a Landsat 9 image from July 8, 2024? I compared the mean normalized difference vegetation index (NDVI) within 3 km of nine communities and three natural areas. The map shows where the sites are; the chart makes the rankings easier to compare.

| Finding | Mean NDVI |
|:--|--:|
| Mount Charleston, highest across the 12 sampled sites | 0.378 |
| Summerlin, highest among the nine sampled communities | 0.179 |
| Mesquite, with only 1,328 valid cells versus roughly 3,480 at most land sites | 0.151 |

![Zone choropleth over Landsat near-infrared imagery, July 8, 2024](assets/zone_choropleth.png)
![Ranked mean NDVI chart for all 12 sites](assets/ranked_ndvi.png)

## How the analysis works

1. Convert site centers from longitude/latitude to WGS 84 / UTM zone 11N (EPSG:32611) before making 3 km buffers.
2. Clip the red and near-infrared bands to each buffer, applying the raster's NoData mask.
3. Calculate NDVI as (NIR − red) / (NIR + red). Compare zone means, valid-cell counts, and the percentage of valid cells with NDVI ≥ 0.4.
4. Pair a geographic map with a ranked chart: one shows spatial context and the other shows comparisons. The map's color scale is capped at ±0.4; the chart shows the full values.

**What this does not tell us:** This is one summer scene, not a year-round ranking. NDVI is a vegetation signal, not a direct measure of percent tree canopy or land use. The buffers describe areas around site centers, not city limits. Part of Mesquite's buffer was outside usable image coverage, so its mean is only for the observed part and should be compared cautiously.

## Explore or run

- [Notebook walkthrough](analysis.ipynb): explore the published results and workflow without needing the original raster.
- [Results CSV](results/zone_ndvi_summary.csv): the original notebook's rounded zone metrics. The original map is preserved in `assets/`; the ranked chart was regenerated from those metrics.
- [Data and rerun notes](data/README.md): raster layout, input schema, attribution, and the full-analysis command.

With Python 3.12, install the dependencies and regenerate the chart:

```sh
python -m pip install -r requirements.txt
python scripts/analyze.py --summary results/zone_ndvi_summary.csv
python -m unittest discover -s tests -v
```

The zonal-analysis tests use a synthetic raster with known values. Course prompts, instructor materials, and original inputs are not bundled. This is a portfolio adaptation of a University of Redlands GIS 667 project; the standalone script and presentation were prepared with AI assistance.
