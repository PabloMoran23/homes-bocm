from __future__ import annotations

import copy
import io
import json
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace
from unittest.mock import patch
from urllib.parse import parse_qs, urlsplit

from pyproj import Transformer

from municipio.geography_control import _official_territory, geography_normalizer, normalize_geometry, normalize_record, official_boundary
from municipio.geography_replay import replay_file
from municipio.geocode import _geocode_records
from municipio.validate import validate_manifest

BOUNDARY = {"type": "Polygon", "coordinates": [[[-4, 40], [-3, 40], [-3, 41], [-4, 41], [-4, 40]]]}
CFG = {"municipal_boundary": BOUNDARY}
POLY = {"type": "Polygon", "coordinates": [[[-3.9, 40.1], [-3.8, 40.1], [-3.8, 40.2], [-3.9, 40.2], [-3.9, 40.1]]]}


class GeographyTest(unittest.TestCase):
    def test_configured_ign_boundary_is_shared_by_geocode_and_validation(self):
        national_code = "34074747186"
        cfg = {"ign_national_code": national_code}
        properties = {"nameunit": "Valladolid", "nationalcode": national_code, "nationallevelname": "Municipio"}
        data = {"numberMatched": 1, "features": [{"properties": properties, "geometry": BOUNDARY}]}
        records = [{"geom_geojson": POLY, "geometry_crs": "EPSG:4326"}]
        manifest = SimpleNamespace(nombre="Valladolid", slug="valladolid", portal=SimpleNamespace(config={}))
        self.addCleanup(official_boundary.cache_clear)
        self.addCleanup(_official_territory.cache_clear)
        with (
            patch("municipio.geography_control.urllib.request.urlopen", return_value=io.BytesIO(json.dumps(data).encode())) as fetch,
            patch("municipio.geocode.manifest_geography_config", return_value=cfg),
        ):
            validation = normalize_record(records[0], cfg=cfg, municipality=manifest.nombre, fetch_boundary=True)
            stats = _geocode_records(records, manifest=manifest, cache={})
        self.assertEqual(validation["geography_validation"]["status"], "valid")
        self.assertEqual(records[0]["geography_validation"]["status"], "valid")
        self.assertEqual(stats["from_geometry"], 1)
        self.assertEqual(fetch.call_count, 1)
        params = parse_qs(urlsplit(fetch.call_args.args[0]).query)
        self.assertEqual(params["nationalcode"], [national_code])
        self.assertEqual(params["nationallevelname"], ["Municipio"])
        self.assertNotIn("nameunit", params)

    def test_configured_ign_boundary_requires_unambiguous_code_name_and_level(self):
        national_code = "34074747186"
        props = {"nameunit": "Valladolid", "nationalcode": national_code, "nationallevelname": "Municipio"}
        self.addCleanup(official_boundary.cache_clear)
        for properties, count in (
            ({**props, "nameunit": "Different municipality"}, 1),
            ({**props, "nationalcode": "34074700000"}, 1),
            ({**props, "nationallevelname": "Provincia"}, 1),
            (props, 2),
        ):
            with self.subTest(properties=properties, count=count):
                official_boundary.cache_clear()
                data = {"numberMatched": count, "features": [{"properties": properties, "geometry": BOUNDARY}]}
                with patch("municipio.geography_control.urllib.request.urlopen", return_value=io.BytesIO(json.dumps(data).encode())):
                    self.assertIsNone(official_boundary("Valladolid", national_code=national_code))

    def test_validate_checks_geometry_against_the_cached_official_boundary(self):
        self.addCleanup(_official_territory.cache_clear)
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp)
            manifest = SimpleNamespace(
                slug="validation", nombre="Validation test", path=directory / "manifest.yaml",
                output_dir=directory, licencias=SimpleNamespace(enabled=True),
                proyectos=SimpleNamespace(enabled=True),
            )
            manifest.path.write_text("geometry:\n  validation:\n    source_crs: EPSG:4326\n")
            outside = {"type": "Point", "coordinates": [-2.8, 40.2]}
            for file in ("proyectos.jsonl", "licencias.jsonl"):
                rows = [{"id": "inside", "geom_geojson": POLY}, {"id": "outside", "geom_geojson": outside}]
                (directory / file).write_text("".join(json.dumps(row) + "\n" for row in rows))
            official = {"geometry": BOUNDARY, "crs": "EPSG:4326", "axis_order": "xy"}
            with patch("municipio.geography_control.official_boundary", return_value=official) as lookup:
                report = validate_manifest(manifest)
                lookup.assert_called_once_with(manifest.nombre)
            for dataset in report["datasets"].values():
                self.assertEqual(dataset["geography_errors"], [{
                    "line": 2, "id": "outside", "errors": {"geometry": "outside_municipality_scope"},
                }])

    def test_declared_projected_crs_and_replay(self):
        x, y = Transformer.from_crs(4326, 25830, always_xy=True).transform(-3.8, 40.2)
        source = {"id": "a", "geom_geojson": {"type": "Point", "coordinates": [x, y]}, "geometry_crs": "EPSG:25830"}
        rec = normalize_record(source, cfg=CFG, municipality="Test")
        self.assertAlmostEqual(rec["lat"], 40.2)
        self.assertAlmostEqual(rec["lng"], -3.8)
        self.assertEqual(rec["geography_original"]["geom_geojson"], source["geom_geojson"])
        self.assertEqual(rec, normalize_record(rec, cfg=CFG, municipality="Test"))
        # A rule/config change reprocesses originals, not already-transformed values.
        rec2 = normalize_record(rec, cfg={**CFG, "axis_order": "yx"}, municipality="Test")
        self.assertEqual(rec2["geography_validation"]["status"], "quarantined")
        recovered = normalize_record(rec2, cfg=CFG, municipality="Test")
        self.assertAlmostEqual(recovered["lng"], -3.8)
        self.assertEqual(rec["geography_validation"]["input_hash"], recovered["geography_validation"]["input_hash"])

    def test_axis_order_explicit_and_unknown_crs(self):
        point = {"type": "Point", "coordinates": [40.2, -3.8]}
        good = normalize_record({"geom_geojson": point, "geometry_crs": "EPSG:4326", "geometry_axis_order": "yx"}, cfg=CFG, municipality="Test")
        self.assertAlmostEqual(good["lat"], 40.2)
        bad = normalize_record({"geom_geojson": point}, cfg=CFG, municipality="Test")
        self.assertNotIn("lat", bad)
        self.assertEqual(bad["geography_validation"]["errors"]["geometry"], "unknown_crs")
        # Apparently plausible coordinates without evidence are not guessed.
        explicit = normalize_record({"lat": 40.2, "lng": -3.8}, cfg=CFG, municipality="Test")
        self.assertEqual(explicit["geography_validation"]["errors"]["coordinates"], "unknown_coordinate_crs")

    def test_nonfinite_range_and_topology(self):
        for point in ([float("nan"), 40], [-3, float("inf")], [-3, 4000000], [40, -3]):
            with self.subTest(point=point):
                rec = normalize_record({"geom_geojson": {"type": "Point", "coordinates": point}, "geometry_crs": "EPSG:4326"}, cfg=CFG, municipality="Test")
                self.assertNotIn("lat", rec)
                json.dumps(rec, allow_nan=False)
        for geometry in ({"type": "FeatureCollection", "features": [{"geometry": POLY}, {"geometry": POLY}]}, {"type": "Polygon", "coordinates": []}, {"type": "unknown", "coordinates": [1, 2]}):
            checked = normalize_record({"geom_geojson": geometry, "geometry_crs": "EPSG:4326"}, cfg=CFG, municipality="Test")
            self.assertIn("geometry", checked["geography_validation"]["errors"])
            self.assertFalse(checked["has_geometry"])
        bowtie = {"type": "Polygon", "coordinates": [[[-3.9, 40.1], [-3.8, 40.2], [-3.9, 40.2], [-3.8, 40.1], [-3.9, 40.1]]]}
        with self.assertRaisesRegex(ValueError, "invalid_topology"):
            normalize_geometry(bowtie, "EPSG:4326")
        unclosed = copy.deepcopy(POLY)
        unclosed["coordinates"][0].pop()
        with self.assertRaisesRegex(ValueError, "unclosed_ring"):
            normalize_geometry(unclosed, "EPSG:4326")

    def test_municipality_scope_requires_all_boundaries_and_evidence(self):
        rec = {"geom_geojson": {"type": "Point", "coordinates": [-2.8, 40.2]}, "geometry_crs": "EPSG:4326"}
        self.assertNotIn("lat", normalize_record(rec, cfg=CFG, municipality="Test"))
        other = {"type": "Polygon", "coordinates": [[[-3, 40], [-2, 40], [-2, 41], [-3, 41], [-3, 40]]]}
        cfg = {"municipal_boundaries": {"Test": BOUNDARY, "Other": other}}
        rec["municipality_scope"] = ["Test", "Other"]
        self.assertNotIn("lat", normalize_record(rec, cfg=cfg, municipality="Test"))
        rec["multimunicipal_evidence"] = "Official instrument explicitly identifies Test and Other"
        self.assertEqual(normalize_record(rec, cfg=cfg, municipality="Test")["lat"], 40.2)
        self.assertNotIn("lat", normalize_record(rec, municipality="Test"))

    def test_single_other_municipality_cannot_override_ingest_scope(self):
        other = {"type": "Polygon", "coordinates": [[[-3, 40], [-2, 40], [-2, 41], [-3, 41], [-3, 40]]]}
        rec = {"geom_geojson": {"type": "Point", "coordinates": [-2.5, 40.5]},
               "geometry_crs": "EPSG:4326", "municipality_scope": ["Other"],
               "municipal_boundaries": {"Other": other}}
        for evidence in (None, "instrument claiming Other only"):
            with self.subTest(evidence=evidence):
                rec["multimunicipal_evidence"] = evidence
                checked = normalize_record(rec, municipality="Test")
                self.assertNotIn("lat", checked)
                self.assertEqual(checked["geography_validation"]["errors"]["geometry"], "ingest_municipality_outside_scope")
        explicit = normalize_record({"lat": 40.5, "lng": -2.5, "coordinates_crs": "EPSG:4326",
                                     "municipality_scope": ["Other"], "municipal_boundaries": {"Other": other}}, municipality="Test")
        self.assertNotIn("lat", explicit)
        self.assertEqual(explicit["geography_validation"]["errors"]["coordinates"], "ingest_municipality_outside_scope")

    def test_unknown_crs_does_not_query_live_boundary(self):
        with patch("municipio.geography_control.official_boundary") as fetch:
            checked = normalize_record({"geom_geojson": POLY}, municipality="Test", fetch_boundary=True)
            self.assertEqual(checked["geography_validation"]["errors"]["geometry"], "unknown_crs")
            checked = normalize_record({"lat": 40.2, "lng": -3.8}, municipality="Test", fetch_boundary=True)
            self.assertEqual(checked["geography_validation"]["errors"]["coordinates"], "unknown_coordinate_crs")
            fetch.assert_not_called()

    def test_sql_quarantine_evidence_replays_without_guessing_crs(self):
        raw = {"lat": None, "lng": None, "_geography_quarantine": {"status": "quarantined", "original": {"lat": 4000000, "lng": 400000}}}
        checked = normalize_record(raw, cfg=CFG, municipality="Test")
        self.assertEqual(checked["geography_original"]["lat"], 4000000)
        self.assertEqual(checked["geography_validation"]["errors"]["coordinates"], "unknown_coordinate_crs")
        self.assertEqual(checked, normalize_record(checked, cfg=CFG, municipality="Test"))
        newer = {**raw, "lat": 40.2, "lng": -3.8, "coordinates_crs": "EPSG:4326"}
        self.assertEqual(normalize_record(newer, cfg=CFG, municipality="Test")["lat"], 40.2)

    def test_two_records_never_leak_element_centroid(self):
        manifest = SimpleNamespace(nombre="Test", slug="test", portal=SimpleNamespace(config={"centroid": [40.7, -3.2]}))
        records = [{"id": "geom", "geom_geojson": POLY, "geometry_crs": "EPSG:4326"}, {"id": "empty"}]
        with patch("municipio.geocode.manifest_geography_config", return_value=CFG), patch("municipio.geocode.official_boundary", return_value=BOUNDARY):
            _geocode_records(records, manifest=manifest, cache={})
        self.assertAlmostEqual(records[0]["lat"], 40.15)
        self.assertLess(abs(records[1]["lat"] - 40.7), 0.002)
        self.assertLess(abs(records[1]["lng"] + 3.2), 0.002)

    def test_geocode_reuses_configured_territory_without_changing_record_overrides(self):
        point = {"lat": 40.2, "lng": -3.8, "coordinates_crs": "EPSG:4326"}
        other = {"type": "Polygon", "coordinates": [[[-3, 40], [-2, 40], [-2, 41], [-3, 41], [-3, 40]]]}
        record_override = {**point, "municipal_boundaries": {"Test": other}}
        expected = [normalize_record(row, cfg=CFG, municipality="Test") for row in (point, point, record_override)]
        with patch("municipio.geography_control.normalize_geometry", wraps=normalize_geometry) as checked:
            normalize = geography_normalizer(cfg=CFG, municipality="Test")
            self.assertEqual([normalize(row) for row in (point, point)], expected[:2])
            self.assertEqual(checked.call_count, 3)  # One boundary, two points.
            self.assertEqual(normalize(record_override), expected[2])

    def test_replay_dry_run_idempotency_and_changed_source_recovery(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "proyectos.jsonl"
            original = {"id": "a", "geom_geojson": POLY}
            path.write_text(json.dumps(original) + "\n")
            before = path.read_bytes()
            report = replay_file(path, cfg=CFG, municipality="Test", fetch_boundary=False)
            self.assertEqual(report["quarantined"], 1)
            self.assertEqual(before, path.read_bytes())
            replay_file(path, cfg={**CFG, "source_crs": "EPSG:4326"}, municipality="Test", apply=True, fetch_boundary=False)
            report = replay_file(path, cfg={**CFG, "source_crs": "EPSG:4326"}, municipality="Test", apply=True, fetch_boundary=False)
            self.assertEqual(report["changed"], 0)
            rows = [json.loads(line) for line in path.read_text().splitlines()]
            self.assertEqual(len(rows), 1)
            rows[0]["geom_geojson"] = {"type": "Point", "coordinates": [-3.6, 40.3]}
            checked = normalize_record(rows[0], cfg={**CFG, "source_crs": "EPSG:4326"}, municipality="Test")
            self.assertEqual(checked["lat"], 40.3)

    def test_actual_alfas_gml_axis_parser_and_arcgis_declaration(self):
        from municipio.adapters.l_alfas_del_pi import _gml_poslist_to_polygon
        from municipio.gis.arcgis import query_mapserver_geojson
        parsed = _gml_poslist_to_polygon("40.1 -3.9 40.1 -3.8 40.2 -3.8 40.1 -3.9")
        self.assertEqual(parsed["coordinates"][0][0], [-3.9, 40.1])
        with patch("municipio.gis.arcgis._http_get_json", return_value={"type": "FeatureCollection", "features": [{"geometry": POLY}]}):
            geom, metadata = query_mapserver_geojson({"mapserver_base": "https://example.test"}, {})
        self.assertEqual(metadata["source_crs"], "EPSG:4326")
        self.assertIn("outSR=4326", metadata["query_url"])
        self.assertEqual(normalize_record({"geom_geojson": geom, "geometry_crs": metadata["source_crs"]}, cfg=CFG, municipality="Test")["geography_validation"]["status"], "valid")

    def test_actual_wfs_adapters_request_declared_crs(self):
        from unittest.mock import MagicMock
        from municipio.adapters.leganes import LeganesAyuntamientoAdapter
        from municipio.adapters.san_sebastian_de_los_reyes import SanSebastianDeLosReyesAyuntamientoAdapter
        response = MagicMock()
        response.__enter__.return_value = response
        response.read.return_value = json.dumps({"features": [{"geometry": POLY, "properties": {}}]}).encode()
        leganes = LeganesAyuntamientoAdapter("leganes")
        with patch("municipio.adapters.leganes.urllib.request.urlopen", return_value=response) as fetch:
            leganes._fetch_wfs_ambitos()
        self.assertIn("srsName=EPSG%3A4326", fetch.call_args.args[0].full_url)
        ssreyes = SanSebastianDeLosReyesAyuntamientoAdapter("san-sebastian-de-los-reyes", {"request_delay_s": 0})
        with patch("municipio.adapters.san_sebastian_de_los_reyes.urllib.request.urlopen", return_value=response) as fetch:
            geometry = ssreyes._wfs_query("test")
        self.assertIn("srsName=EPSG%3A4326", fetch.call_args.args[0].full_url)
        self.assertEqual(geometry["geometry_crs"], "EPSG:4326")

    def test_direct_save_guards_before_sql_and_clears_stale_coords(self):
        from unittest.mock import MagicMock
        from db import ingest
        connection = MagicMock()
        connection.__enter__.return_value = connection
        source = {"id": "invalid", "lat": 4000000, "lng": 400000, "coordinates_crs": "EPSG:4326", "municipal_boundary": BOUNDARY}
        with patch.object(ingest, "_owned_conn", return_value=connection), patch.object(ingest, "execute_values") as execute:
            ingest.save_proyectos([source])
        sql, tuples = execute.call_args.args[1:3]
        self.assertIsNone(tuples[0][ingest._PROYECTO_UPSERT_COLS.index("lat")])
        self.assertIn("lat = EXCLUDED.lat", sql)
        self.assertIn("geom_geojson = EXCLUDED.geom_geojson", sql)
        with patch.object(ingest, "_owned_conn", return_value=connection), patch.object(ingest, "_next_licencia_ids", return_value={"invalid": 1}), patch.object(ingest, "execute_values") as execute:
            ingest.save_licencias([source])
        sql, tuples = execute.call_args.args[1:3]
        self.assertIsNone(tuples[0][12])
        self.assertIsNone(tuples[0][13])
        self.assertIn("lat = EXCLUDED.lat", sql)

    def test_readonly_database_control_queues_originals_and_recovery(self):
        from unittest.mock import MagicMock
        from municipio.geography_replay import inspect_database
        connection = MagicMock()
        cursor = connection.cursor.return_value.__enter__.return_value
        cursor.fetchmany.side_effect = [[{"id": "bad", "municipio": "Test", "municipio_slug": "test", "lat": 4000000, "lng": 400000, "geom_geojson": None, "source_original": {}},
                                        {"id": "recover", "municipio": "Test", "municipio_slug": "test", "lat": 4000000, "lng": 400000, "geom_geojson": None,
                                         "source_original": {"lat": 40.2, "lng": -3.8, "coordinates_crs": "EPSG:4326", "municipal_boundary": BOUNDARY}}], [], [], []]
        with patch("municipio.geography_replay.load_manifest", side_effect=FileNotFoundError), patch("municipio.geography_control.official_boundary", return_value=BOUNDARY):
            report = inspect_database(connection)
        connection.set_session.assert_not_called()
        self.assertEqual(cursor.execute.call_args_list[0].args[0], "SET TRANSACTION READ ONLY")
        self.assertEqual(report["needs_replay"], 2)
        self.assertEqual(report["quarantined"], 1)
        self.assertEqual(report["replay_queue"][1]["action"], "publish_validated_replay")
        self.assertEqual(report["replay_queue"][1]["proposed_geography"]["lat"], 40.2)
        for call in cursor.execute.call_args_list[1:]:
            self.assertTrue(call.args[0].startswith("SELECT"))
        source = {"geom_geojson": POLY, "geometry_crs": "EPSG:4326", "_entity_policy": {"status": "x"}, "_semantic_contract": {"status": "y"}}
        checked = normalize_record(source, cfg=CFG, municipality="Test")
        changed = copy.deepcopy(checked)
        changed["_semantic_contract"]["status"] = "z"
        replay = normalize_record(changed, cfg=CFG, municipality="Test")
        self.assertEqual(checked["geography_validation"], replay["geography_validation"])
        self.assertEqual(replay["_entity_policy"], source["_entity_policy"])

    def test_direct_db_mapping_guard(self):
        from db.ingest import _checked_project_row, portal_proyecto_row
        from psycopg2.extras import Json
        invalid = {"id": "direct", "lat": float("inf"), "lng": -3.8, "coordinates_crs": "EPSG:4326", "municipal_boundary": BOUNDARY}
        mapped = portal_proyecto_row(invalid, slug="unknown", nombre="Test")
        self.assertIsNone(mapped["lat"])
        direct = _checked_project_row({**invalid, "municipio": "Test", "geom_geojson": Json({"type": "Point", "coordinates": [1, 5000000]})})
        self.assertIsNone(direct["lat"])
        self.assertFalse(direct["has_geometry"])


if __name__ == "__main__":
    unittest.main()
