from __future__ import annotations

import hashlib
import unittest
from urllib.parse import parse_qs, urlparse
from unittest.mock import patch

from municipio.adapters.la_pobla_de_segur import (
    ENS,
    LaPoblaDeSegurAyuntamientoAdapter,
)


class LaPoblaDeSegurBoardTests(unittest.TestCase):
    def setUp(self):
        self.adapter = LaPoblaDeSegurAyuntamientoAdapter("la-pobla-de-segur")

    def test_reads_all_pages_and_preserves_non_urbanism_notices(self):
        pages = {
            0: [{
                "id_edicte": "900001",
                "titol": "Anunci de contractació temporal de la biblioteca",
                "descripcio": "Bases i convocatòria adjuntes",
                "data_publicacio": "2026-12-01",
                "data_retirada": "2026-12-20",
                "tags": ["ACTIU"],
                "classificacions": [{
                    "concepte": "Tipus de documents",
                    "categoria": "Publicació",
                    "subcategoria": "Anunci",
                    "tipus": 1,
                }],
            }],
            1: [{
                "id_edicte": "900002",
                "titol": "Ordenança fiscal reguladora",
                "descripcio": "Aprovació inicial",
                "data_publicacio": "2026-11-28",
                "data_retirada": None,
                "tags": ["ACTIU"],
                "classificacions": [{
                    "concepte": "Matèries",
                    "categoria": "Recursos Econòmics",
                    "subcategoria": "Taxes, impostos i preus públics",
                    "tipus": 2,
                }],
            }],
        }

        def fake_json(url):
            page = int(parse_qs(urlparse(url).query)["page"][0])
            return {"totalEdictes": 2, "edictes": pages[page]}

        self.adapter._json = fake_json
        self.adapter._detail = lambda eid: ({"documents": [], "adjunts": []}, None)
        self.adapter._evidence = lambda eid: ({
            "EXPEDIENT": f"GES {eid} / 2026",
            "FITXER": "document.pdf",
        }, None)
        result = self.adapter.read_anuncios("https://tauler.seu.cat/inici.do?idens=2517130008")

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(result.anuncios[0]["documento_id"], "900001")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result.anuncios[0]["fecha_fin"], "2026-12-20")
        self.assertEqual(result.anuncios[0]["expediente"], "GES 900001 / 2026")
        self.assertEqual(result.anuncios[0]["archivo"], "document.pdf")
        self.assertEqual(result.anuncios[0]["procedimiento"], ["Anunci"])
        self.assertEqual(result.anuncios[1]["categoria"], ["Recursos Econòmics"])
        self.assertTrue(result.anuncios[0]["id"].startswith("aoc-etauler-"))

    def test_stable_ids_include_the_official_organization_and_notice_id(self):
        self.assertEqual(ENS, "2517130008")
        self.adapter._json = lambda url: {
            "totalEdictes": 1,
            "edictes": [{
                "id_edicte": "44", "titol": "Avís", "descripcio": "", "tags": [],
                "data_publicacio": "2026-01-03", "data_retirada": None,
                "classificacions": [],
            }],
        }
        self.adapter._detail = lambda eid: ({}, None)
        self.adapter._evidence = lambda eid: ({}, None)
        first = self.adapter.read_anuncios("https://tauler.seu.cat/inici.do?idens=2517130008")
        again = self.adapter.read_anuncios("https://tauler.seu.cat/inici.do?idens=2517130008")
        self.assertEqual(first.anuncios[0]["id"], again.anuncios[0]["id"])
        expected = "aoc-etauler-" + hashlib.sha256(f"{ENS}|44".encode()).hexdigest()[:24]
        self.assertEqual(first.anuncios[0]["id"], expected)

    def test_planning_query_keeps_municipal_scope_and_source_labels(self):
        def fake_rpuc(url):
            if "/avancada?" in url:
                return {
                    "totals": 1,
                    "llistat": [{
                        "codi": "300001",
                        "municipi": "Tremp",
                        "tema": "Pla territorial aplicable",
                        "instrumentca": "Pla director urbanístic",
                        "data": "2025-03-01 00:00:00.0",
                        "dataAprovacio": None,
                        "dataPublicacio": None,
                    }],
                }
            return {
                "codintExp": "300001",
                "municipi": "Tremp",
                "documents": [{"idDocument": 17, "nomDocument": "pla.pdf"}],
            }

        self.adapter._rpuc_json = fake_rpuc
        rows = self.adapter._read_rpuc_projects()
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "rpuc-300001")
        self.assertEqual(rows[0]["municipio"], "La Pobla de Segur")
        self.assertEqual(rows[0]["municipi_font"], "Tremp")
        self.assertEqual(rows[0]["codigo_ine"], "25171")
        self.assertEqual(rows[0]["fecha"], "2025-03-01")
        self.assertIn("documentId=17", rows[0]["documentos"][0]["url"])


if __name__ == "__main__":
    unittest.main()
