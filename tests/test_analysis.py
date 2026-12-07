import tempfile
import unittest
from pathlib import Path

import numpy as np
import pandas as pd

from scripts.analyze import calculate_ndvi, make_chart, rank_sites, summarize


class WorkflowTests(unittest.TestCase):
    def test_ratio_excludes_invalid_cells(self):
        nd = calculate_ndvi([0.2, 0.0, np.nan, 0.6], [0.6, 0.0, 0.9, 0.2])
        np.testing.assert_allclose(nd, [0.5, np.nan, np.nan, -0.5], atol=1e-6)
        self.assertEqual(summarize(nd), (2, 0, 50))
        self.assertEqual(summarize(np.array([np.nan]))[0], 0)

    def test_published_summary_and_chart(self):
        d = pd.read_csv("results/zone_ndvi_summary.csv")
        self.assertEqual(len(d), 12)
        self.assertEqual(d.loc[d["mean_ndvi"].idxmax(), "name"], "Mount Charleston")
        cities = d[d["type"] == "community"]
        self.assertEqual(cities.loc[cities["mean_ndvi"].idxmax(), "name"], "Summerlin")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t) / "chart.png"
            make_chart(d, p, "Test")
            self.assertEqual(p.read_bytes()[:8], b"\x89PNG\r\n\x1a\n")

    def test_spatial_workflow_on_synthetic_raster(self):
        try:
            import geopandas
            import rasterio
            from rasterio.transform import from_origin
        except ImportError:
            self.skipTest("Full spatial test needs geopandas and rasterio.")
        with tempfile.TemporaryDirectory() as t:
            p = Path(t)
            x, y = 670000, 4000000
            g = geopandas.GeoSeries(geopandas.points_from_xy([x], [y]), crs="EPSG:32611").to_crs(4326)[0]
            (p / "sites.csv").write_text(f"name,type,lon,lat\nFixture,community,{g.x},{g.y}\nOutside,community,-111,39\n")
            with rasterio.open(p / "sample.tif", "w", driver="GTiff", width=10, height=10,
                               count=2, dtype="uint16", crs="EPSG:32611",
                               transform=from_origin(x-450, y+450, 90, 90), nodata=0) as dst:
                dst.write(np.full((10,10), 2000, dtype="uint16"), 1)
                dst.write(np.full((10,10), 6000, dtype="uint16"), 2)
            d = rank_sites(p / "sites.csv", p / "sample.tif", 1, 2, 0.0001, 0, 330)
            self.assertAlmostEqual(d.iloc[0]["mean_ndvi"], 0.5, places=6)
            self.assertEqual(d.iloc[0]["pct_dense"], 100)
            self.assertEqual(d.iloc[1]["valid_cells"], 0)


if __name__ == "__main__":
    unittest.main()
