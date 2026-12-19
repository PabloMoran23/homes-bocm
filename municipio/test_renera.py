import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.error import URLError

from municipio.adapters.renera import (
    RENERA_INE,
    ReneraAyuntamientoAdapter,
    parse_siu_features,
)


def feature(**overrides):
    attrs = {
        "COD_INE": RENERA_INE,
        "COD_PROV": "19",
        "MUNICIPIO": "Renera",
        "PLAN_": "NNSS-B",
        "NOM_PLAN": "Normas Subsidiarias tipo b",
        "FECHA_APRO": 459993600000,
        "FECHA_ACTU": 1522108800000,
        "DESCARGA": (
            "https://ficheroscomunes.castillalamancha.es/planeamiento/"
            "GUADALAJARA/19233_RENERA.zip"
        ),
        "DISPONIBLE": "SI",
        "OBSERVAC": None,
    }
    attrs.update(overrides)
    return {"features": [{"attributes": attrs}]}


class ReneraSiuTests(unittest.TestCase):
    def test_parses_the_official_subsidiary_norms(self):
        rows = parse_siu_features(feature())
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], "renera-siu-19233-nnss-b")
        self.assertEqual(row["codigo_ine"], "19233")
        self.assertEqual(row["titulo"], "Normas Subsidiarias tipo b de Renera")
        self.assertEqual(row["fecha_aprobacion"], "1984-07-30")
        self.assertEqual(row["fecha_actualizacion"], "2018-03-27")
        self.assertEqual(row["documentos"][0]["url"], row["url"])
        self.assertTrue(row["url"].startswith("https://ficheroscomunes.castillalamancha.es/"))

    def test_rejects_other_municipality_bad_link_or_empty_layer(self):
        with self.assertRaises(ValueError):
            parse_siu_features(feature(COD_INE="02048"))
        with self.assertRaises(ValueError):
            parse_siu_features(feature(DESCARGA="https://example.test/renera.zip"))
        with self.assertRaises(ValueError):
            parse_siu_features(feature(DISPONIBLE="NO"))
        with self.assertRaises(ValueError):
            parse_siu_features({"features": []})

    def test_update_keeps_siu_when_the_sede_does_not_answer(self):
        adapter = ReneraAyuntamientoAdapter("renera")
        payload = json.dumps(feature()).encode()

        class Resp:
            def read(self):
                return payload

            def __enter__(self):
                return self

            def __exit__(self, *args):
                return False

        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "proyectos.jsonl"
            state = Path(tmp) / "state.json"
            with patch.object(adapter, "_collect_board", return_value=[]), patch.object(
                adapter, "_collect_tramites", return_value=[]
            ), patch("municipio.adapters.renera.urllib.request.urlopen", return_value=Resp()):
                result = adapter.update_proyectos(out, state)
            written = [json.loads(line) for line in out.read_text().splitlines() if line.strip()]
        self.assertEqual(result["rows"], 1)
        self.assertEqual(written[0]["origen"], "planeamiento_municipal_siu")
        self.assertNotIn("lat", written[0])

    def test_sede_timeout_does_not_drop_the_siu_record(self):
        adapter = ReneraAyuntamientoAdapter("renera")
        with patch.object(adapter, "_fetch", side_effect=URLError("timed out")), patch.object(
            adapter, "_collect_siu", return_value=parse_siu_features(feature())
        ):
            rows = []
            for item in adapter._collect_board():
                rec = adapter._board_to_proyecto(item)
                if rec:
                    rows.append(rec)
            rows.extend(adapter._collect_siu())
        self.assertEqual([r["origen"] for r in rows], ["planeamiento_municipal_siu"])


if __name__ == "__main__":
    unittest.main()
