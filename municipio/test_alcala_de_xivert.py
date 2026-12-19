import unittest
import xml.etree.ElementTree as ET

from municipio.adapters.alcala_de_xivert import (
    AlcalaDeXivertAyuntamientoAdapter,
    _parse_gml_feature,
    wfs_bbox,
)

GML = """<?xml version="1.0" encoding="UTF-8"?>
<wfs:FeatureCollection xmlns:wfs="http://www.opengis.net/wfs/2.0"
    xmlns:gml="http://www.opengis.net/gml"
    xmlns:ms="http://mapserver.gis.umn.edu/mapserver">
  <wfs:member>
    <ms:InventarioSuSuz>
      <ms:cod_ine_mun>12004</ms:cod_ine_mun>
      <ms:noms_mun>Alcalà de Xivert</ms:noms_mun>
      <ms:pp>UE-1</ms:pp>
      <gml:boundedBy><gml:Envelope/></gml:boundedBy>
    </ms:InventarioSuSuz>
  </wfs:member>
  <wfs:member>
    <ms:InventarioSuSuz>
      <ms:cod_ine_mun>12089</ms:cod_ine_mun>
      <ms:noms_mun>Peníscola</ms:noms_mun>
    </ms:InventarioSuSuz>
  </wfs:member>
</wfs:FeatureCollection>
"""


class AlcalaDeXivertWfsTests(unittest.TestCase):
    def test_bbox_uses_wfs2_lat_lon_order(self):
        box = wfs_bbox([40.3025, 0.2258])
        self.assertEqual("40.1025,-0.0742,40.5025,0.5258,EPSG:4326", box)
        self.assertIsNone(wfs_bbox(None))

    def test_parser_keeps_only_the_municipality(self):
        root = ET.fromstring(GML)
        members = root.findall(".//{http://www.opengis.net/wfs/2.0}member")
        kept = [row for member in members if (row := _parse_gml_feature(member, "12004"))]
        self.assertEqual(1, len(kept))
        self.assertEqual("UE-1", kept[0]["props"]["pp"])

    def test_wfs_request_is_clipped_to_the_municipality(self):
        adapter = AlcalaDeXivertAyuntamientoAdapter(
            "alcala-de-xivert",
            {
                "request_delay_s": 0,
                "centroid": [40.3025, 0.2258],
                "geometry": {"ine_municipio": "12004"},
            },
        )
        seen: list[str] = []

        def fetch(url: str, *, timeout: int = 120) -> bytes:
            seen.append(url)
            return GML.encode()

        adapter._fetch_bytes = fetch  # type: ignore[method-assign]
        rows = adapter._load_wfs_ambitos()
        self.assertEqual(1, len(rows))
        self.assertEqual(1, len(seen))
        self.assertIn("BBOX=40.1025%2C-0.0742%2C40.5025%2C0.5258%2CEPSG%3A4326", seen[0])
        self.assertIn("STARTINDEX=0", seen[0])
        self.assertNotIn("STARTINDEX=200", seen[0])

    def test_missing_centroid_does_not_scan_the_regional_layer(self):
        adapter = AlcalaDeXivertAyuntamientoAdapter(
            "alcala-de-xivert",
            {"request_delay_s": 0},
        )
        called = False

        def fetch(url: str, *, timeout: int = 120) -> bytes:
            nonlocal called
            called = True
            return b""

        adapter._fetch_bytes = fetch  # type: ignore[method-assign]
        self.assertEqual([], adapter._load_wfs_ambitos())
        self.assertFalse(called)


if __name__ == "__main__":
    unittest.main()
