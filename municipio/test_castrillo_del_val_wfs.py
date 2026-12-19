"""IDECyL WFS filter for Castrillo del Val."""
from __future__ import annotations

import json
import unittest
import urllib.parse

from municipio.adapters.castrillo_del_val import CastrilloDelValAyuntamientoAdapter, WFS_LAYERS


class CastrilloWfsFilterTests(unittest.TestCase):
    def test_collects_instruments_with_c_prov_mun(self) -> None:
        adapter = CastrilloDelValAyuntamientoAdapter(
            "castrillo-del-val",
            {"request_delay_s": 0, "wfs_c_mun": "09086"},
        )
        seen: list[str] = []
        payload = {
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "n_titulo": "NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL",
                        "n_mun": "Castrillo del Val",
                        "c_prov_mun": "09086",
                        "c_plan": "09086-NS-1",
                        "n_instrum": "NS",
                        "url_doc_info": "https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=1",
                    },
                    "geometry": {"type": "Point", "coordinates": [-3.52, 42.32]},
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
            self.assertEqual(query["CQL_FILTER"], ["c_prov_mun = '09086'"])
        self.assertEqual(len(rows), len(WFS_LAYERS))
        self.assertEqual(rows[0]["titulo"], "NORMAS SUBSIDIARIAS DE PLANEAMIENTO MUNICIPAL")
        self.assertEqual(rows[0]["origen"], "idecyl_wfs")
        self.assertAlmostEqual(rows[0]["lat"], 42.32)
        self.assertAlmostEqual(rows[0]["lon"], -3.52)


if __name__ == "__main__":
    unittest.main()
