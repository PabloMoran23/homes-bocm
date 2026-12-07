from __future__ import annotations

import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.el_pla_de_santa_maria import ElPlaDeSantaMariaAdapter


class ElPlaDeSantaMariaAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = ElPlaDeSantaMariaAdapter("el-pla-de-santa-maria")
        self.board = "https://tauler.seu-e.cat/inici?idEns=4310800000"

    def test_normalizes_non_urbanism_notice_and_original_metadata(self):
        detail = {
            "id_edicte": "9001",
            "titol": "Convocatòria de plaça d'administratiu",
            "descripcio": "Bases del procés de selecció de personal.",
            "data_publicacio": "03/02/2025",
            "data_retirada": "2025-02-20",
            "classificacions": [{
                "concepte": "Matèries", "categoria": "Recursos Humans",
                "subcategoria": "Dotació de personal", "tipus": 2,
            }],
            "tags": ["HISTORIC"],
            "documents": [{"uuidEdicte": "doc-1", "uuidDiligencia": "dil-1"}],
        }
        evidence = ('<Evidencia><Parametre nom="EXPEDIENT">RH-02/2025</Parametre>'
                    '<Parametre nom="FITXER">bases.pdf</Parametre></Evidencia>')
        row = self.adapter._normalize(detail, self.board, evidence)
        self.assertEqual(row["id"], "aoc-etau-4310800000-9001")
        self.assertEqual(row["fecha_publicacion"], "2025-02-03")
        self.assertEqual(row["fecha_fin"], "2025-02-20")
        self.assertEqual(row["expediente"], "RH-02/2025")
        self.assertIn("Recursos Humans", row["categoria"])
        self.assertEqual(row["clasificaciones_originales"], detail["classificacions"])
        self.assertEqual(row["nombre_archivo"], "bases.pdf")
        self.assertTrue(any(x["tipo"] == "diligencia" for x in row["adjuntos"]))

    def test_reads_all_pages_and_deduplicates_notices(self):
        calls = []
        pages = {
            0: {"totalEdictes": 2, "totalPages": 2, "currentPage": 0,
                "edictes": [{"id_edicte": "101"}]},
            1: {"totalEdictes": 2, "totalPages": 2, "currentPage": 1,
                "edictes": [{"id_edicte": "102"}]},
        }

        def fake_fetch(request):
            calls.append(request.full_url)
            parsed = urlparse(request.full_url)
            if "/api/edictes?" in request.full_url:
                self.assertEqual(json.loads(request.data), {"state": 0})
                query = parse_qs(parsed.query)
                self.assertEqual(query["ens"], ["4310800000"])
                return json.dumps(pages[int(query["page"][0])])
            if "/evidencia?" in request.full_url:
                return "<Evidencia/>"
            eid = parsed.path.rsplit("/", 1)[-1]
            return json.dumps({
                "id_edicte": eid, "titol": f"Anunci municipal {eid}",
                "descripcio": "Acta d'una sessió municipal.",
                "data_publicacio": "2025-01-02", "data_retirada": None,
                "classificacions": [{"concepte": "Tipus de documents",
                                     "categoria": "Publicació", "subcategoria": "Anunci"}],
                "tags": ["ACTIU"], "documents": [], "adjunts": [], "referencies": [],
            })

        result = self.adapter.read_anuncios(self.board, fetch=fake_fetch, page_size=1)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([x["documento_id"] for x in result.anuncios], ["101", "102"])
        self.assertEqual(len([c for c in calls if "/api/edictes?" in c]), 2)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2025-01-02")

    def test_bad_initial_list_fails_instead_of_claiming_empty_complete_board(self):
        with self.assertRaises(ValueError):
            self.adapter.read_anuncios(self.board, fetch=lambda request: "{}")

    def test_retired_detail_keeps_listing_and_signed_evidence_metadata(self):
        def fake_fetch(request):
            if "/api/edictes?" in request.full_url:
                return json.dumps({"totalEdictes": 1, "totalPages": 1,
                                   "edictes": [{"id_edicte": "88", "titol": "Edicte", "data_publicacio": "2018-11-06",
                                                "data_retirada": "2018-11-20", "tags": ["NO_VISIBLE"]}]})
            if "/evidencia?" in request.full_url:
                return '<Evidencia><Parametre nom="EXPEDIENT">Exp. 88</Parametre><Parametre nom="FITXER">edicte.pdf</Parametre></Evidencia>'
            raise OSError("edict is retired")

        result = self.adapter.read_anuncios(self.board, fetch=fake_fetch)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["expediente"], "Exp. 88")
        self.assertEqual(result.anuncios[0]["nombre_archivo"], "edicte.pdf")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2018-11-06")


if __name__ == "__main__":
    unittest.main()
