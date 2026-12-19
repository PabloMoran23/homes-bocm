import unittest

from municipio.adapters.pinto import sit_rows_from_features


FEATURE = {
    "type": "Feature",
    "properties": {
        "DS_MUNICIPIO": "PINTO",
        "DS_NOMB_AMB": "UE-31 CALLE SAN MARCOS",
        "DS_FIG_DES": "Estudio Detalle",
        "DS_DOCU": "PLAN GENERAL",
        "FC_AC": "2002-08-29",
        "FC_BOCM": "2002-09-09",
        "CD_UNI": "PG_113_UE31",
    },
    "geometry": {
        "type": "Polygon",
        "coordinates": [[[-3.70, 40.24], [-3.69, 40.24], [-3.69, 40.25], [-3.70, 40.24]]],
    },
}


class PintoSitTests(unittest.TestCase):
    def test_sit_feature_becomes_a_planning_row(self):
        rows = sit_rows_from_features([FEATURE])
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "UE-31 CALLE SAN MARCOS — Estudio Detalle")
        self.assertEqual(row["tipo"], "estudio de detalle")
        self.assertEqual(row["fecha"], "2002-08-29")
        self.assertEqual(row["origen"], "sit_wfs")
        self.assertEqual(row["ambito_sit"], "UE-31 CALLE SAN MARCOS")
        self.assertEqual(row["documento"], "PLAN GENERAL")
        self.assertEqual(row["geom_geojson"]["type"], "Polygon")
        self.assertAlmostEqual(row["lat"], 40.245)
        self.assertAlmostEqual(row["lon"], -3.695)

    def test_sit_parser_drops_other_municipalities_and_blank_names(self):
        other = {
            "properties": {"DS_MUNICIPIO": "VALDEMORO", "DS_NOMB_AMB": "UE-1"},
        }
        blank = {"properties": {"DS_MUNICIPIO": "PINTO", "DS_NOMB_AMB": "  "}}
        self.assertEqual(sit_rows_from_features([other, blank, "nope"]), [])

    def test_sit_parser_dedups_by_unit_code(self):
        twin = {"properties": dict(FEATURE["properties"])}
        rows = sit_rows_from_features([FEATURE, twin])
        self.assertEqual(len(rows), 1)


if __name__ == "__main__":
    unittest.main()
