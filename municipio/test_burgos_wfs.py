"""IDECyL WFS filter for Burgos."""
from __future__ import annotations

import json
import unittest
import urllib.parse

from municipio.adapters.burgos import BurgosAyuntamientoAdapter, WFS_LAYERS


class BurgosWfsFilterTests(unittest.TestCase):
    def test_collects_instruments_with_c_prov_mun(self) -> None:
        adapter = BurgosAyuntamientoAdapter("burgos", {"request_delay_s": 0, "wfs_c_mun": "09059"})
        seen: list[str] = []
        payload = {
            "numberMatched": 1,
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "n_titulo": "PLAN GENERAL DE ORDENACIÓN URBANA (REVISIÓN)",
                        "n_mun": "Burgos",
                        "c_prov_mun": "09059",
                        "c_plan": "09059-PG-1",
                        "n_instrum": "PG",
                        "f_aprob": "2014-07-18",
                        "url_doc_info": "https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=1",
                    },
                    "geometry": {"type": "Point", "coordinates": [-3.6969, 42.3439]},
                }
            ],
        }

        def fake_fetch(url: str) -> str:
            seen.append(url)
            return json.dumps(payload)

        adapter._fetch = fake_fetch  # type: ignore[method-assign]
        rows = adapter._collect_wfs_proyectos()

        self.assertEqual(len(seen), len(WFS_LAYERS))
        for url in seen:
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            self.assertEqual(query["CQL_FILTER"], ["c_prov_mun = '09059'"])
        self.assertEqual(len(rows), len(WFS_LAYERS))
        self.assertEqual(rows[0]["titulo"], "PLAN GENERAL DE ORDENACIÓN URBANA (REVISIÓN)")
        self.assertEqual(rows[0]["tipo"], "plan general")
        self.assertEqual(rows[0]["fecha"], "2014-07-18")
        self.assertEqual(rows[0]["origen"], "idecyl_wfs")
        self.assertAlmostEqual(rows[0]["lat"], 42.3439)
        self.assertAlmostEqual(rows[0]["lon"], -3.6969)

    def test_refuses_a_truncated_layer(self) -> None:
        adapter = BurgosAyuntamientoAdapter("burgos", {"request_delay_s": 0})

        def fake_fetch(url: str) -> str:
            return json.dumps({"numberMatched": 3, "features": [{"properties": {"n_titulo": "Uno", "c_prov_mun": "09059"}}]})

        adapter._fetch = fake_fetch  # type: ignore[method-assign]
        with self.assertRaisesRegex(ValueError, "devolvió 1 de 3"):
            adapter._collect_wfs_proyectos()


if __name__ == "__main__":
    unittest.main()
