from __future__ import annotations

import json
import unittest
from http.client import IncompleteRead
from unittest.mock import MagicMock, patch
from urllib.parse import parse_qs, urlsplit
from urllib.request import OpenerDirector

from municipio.adapters.valladolid import DEFAULT_DROUS_LAYERS, ValladolidAyuntamientoAdapter
from municipio.geography_control import normalize_record
from municipio.manifest import load_manifest


class ValladolidDrousGeographyTest(unittest.TestCase):
    def setUp(self):
        self.adapter = ValladolidAyuntamientoAdapter("valladolid")

    def test_geojson_shape_declares_the_crs_requested_from_arcgis(self):
        geom = {
            "type": "Polygon",
            "coordinates": [[[-4.721, 41.642], [-4.720, 41.642], [-4.720, 41.643], [-4.721, 41.642]]],
        }
        boundary = {
            "type": "Polygon",
            "coordinates": [[[-4.8, 41.6], [-4.6, 41.6], [-4.6, 41.7], [-4.8, 41.7], [-4.8, 41.6]]],
        }
        for layer in DEFAULT_DROUS_LAYERS:
            with self.subTest(year=layer["year"]):
                url = self.adapter._drous_query_url(layer["url"], offset=0, count=1, geometry=True)
                params = parse_qs(urlsplit(url).query)
                self.assertEqual(params["f"], ["geojson"])
                self.assertEqual(params["outSR"], ["4326"])
                record = self.adapter._drous_feature_to_licencia(
                    {"properties": {"JOIN_NUMER": "12345"}, "geometry": geom},
                    layer_url=layer["url"], query_url=url, year=layer["year"],
                )
                self.assertEqual(record["geometry_crs"], "EPSG:4326")
                validated = normalize_record(
                    record, municipality="Valladolid",
                    cfg={"municipal_boundary": {"geometry": boundary, "crs": "EPSG:4326", "axis_order": "xy"}},
                )
                self.assertEqual(validated["geography_validation"]["status"], "valid")
                self.assertEqual(validated["geom_geojson"], geom)
                self.assertLess(validated["lon"], 0)
                self.assertGreater(validated["lat"], 40)

    def test_record_without_geometry_does_not_claim_a_crs(self):
        layer = DEFAULT_DROUS_LAYERS[0]
        url = self.adapter._drous_query_url(layer["url"], offset=0, count=1, geometry=True)
        record = self.adapter._drous_feature_to_licencia(
            {"properties": {"JOIN_NUMER": "12345"}},
            layer_url=layer["url"], query_url=url, year=layer["year"],
        )
        self.assertNotIn("geometry_crs", record)
        self.assertIsNone(record["lat"])
        self.assertIsNone(record["lon"])

    def test_manifest_requests_short_drous_pages(self):
        adapter = ValladolidAyuntamientoAdapter(
            "valladolid", load_manifest("valladolid").portal.config
        )
        self.assertEqual(adapter.drous_page_size, 50)
        self.assertEqual(ValladolidAyuntamientoAdapter("valladolid").drous_page_size, 50)

    def test_fetch_json_retries_an_interrupted_drous_page(self):
        payload = {"type": "FeatureCollection", "features": [{"id": 1}]}
        body = json.dumps(payload).encode()
        truncated = MagicMock()
        truncated.__enter__.return_value = truncated
        truncated.read.side_effect = IncompleteRead(body[:12])
        complete = MagicMock()
        complete.__enter__.return_value = complete
        complete.read.return_value = body
        complete.headers = {}
        adapter = ValladolidAyuntamientoAdapter("valladolid", {"request_delay_s": 0})
        url = adapter._drous_query_url(
            DEFAULT_DROUS_LAYERS[0]["url"], offset=0, count=1, geometry=True
        )
        with (
            patch("municipio.http.time.sleep"),
            patch.object(OpenerDirector, "open", side_effect=[truncated, complete]) as open_request,
        ):
            self.assertEqual(adapter._fetch_json(url), payload)
        self.assertEqual(open_request.call_count, 2)
