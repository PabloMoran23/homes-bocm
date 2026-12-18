"""IDECyL WFS filter for Arcos de la Llana."""
from __future__ import annotations

import json
import unittest
import urllib.parse

from municipio.adapters.arcos_de_la_llana import ArcosDeLaLlanaAyuntamientoAdapter, WFS_LAYERS


class ArcosWfsFilterTests(unittest.TestCase):
    def test_collects_instruments_with_c_prov_mun(self) -> None:
        adapter = ArcosDeLaLlanaAyuntamientoAdapter(
            "arcos-de-la-llana",
            {"request_delay_s": 0, "wfs_c_mun": "09023"},
        )
        seen: list[str] = []
        payload = {
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "n_titulo": "NORMAS URBANÍSTICAS MUNICIPALES",
                        "n_mun": "Arcos",
                        "c_prov_mun": "09023",
                        "c_plan": "09023-PU-1",
                        "n_instrum": "NUM",
                        "url_doc_info": "https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=1",
                    },
                    "geometry": {"type": "Point", "coordinates": [-3.75, 42.27]},
                }
            ]
        }

        def fake_fetch(url: str) -> str:
            seen.append(url)
            return json.dumps(payload)

        adapter._fetch = fake_fetch  # type: ignore[method-assign]
        rows = adapter._collect_wfs_proyectos()

        self.assertEqual(len(seen), len(WFS_LAYERS))
        for url in seen:
            query = urllib.parse.parse_qs(urllib.parse.urlparse(url).query)
            self.assertEqual(query["CQL_FILTER"], ["c_prov_mun = '09023'"])
        self.assertEqual(len(rows), len(WFS_LAYERS))
        self.assertEqual(rows[0]["titulo"], "NORMAS URBANÍSTICAS MUNICIPALES")
        self.assertEqual(rows[0]["origen"], "idecyl_wfs")
        self.assertAlmostEqual(rows[0]["lat"], 42.27)
        self.assertAlmostEqual(rows[0]["lon"], -3.75)


if __name__ == "__main__":
    unittest.main()
