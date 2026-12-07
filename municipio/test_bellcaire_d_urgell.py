import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.bellcaire_d_urgell import (
    ADMIN_BOARD,
    ENS_ID,
    ETAULER,
    BellcaireDUrgellAdapter,
)


class BellcaireDUrgellAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = BellcaireDUrgellAdapter("bellcaire-d-urgell")

    def test_non_urbanism_notice_preserves_original_category_and_explicit_dates(self):
        rows = self.adapter.parse_listing({"edictes": [{
            "id_edicte": "12345",
            "titol": "Oferta Pública d’Ocupació 2026",
            "descripcio": "Convocatòria de personal municipal.",
            "data_publicacio": "06/11/2026",
            "data_retirada": None,
            "classificacions": [{
                "concepte": "MATÈRIES", "categoria": "Oferta Pública d'Ocupació",
                "subcategoria": None, "tipus": 2,
            }],
        }]})
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "Oferta Pública d’Ocupació 2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-06")
        self.assertIsNone(notice["fecha_fin"])
        self.assertIn("Oferta Pública d'Ocupació", notice["categoria"])
        self.assertEqual(notice["id"], "bellcaire-urgell-etauler-12345")
        self.assertEqual(notice["url"], f"{ETAULER}/detall?idEns={ENS_ID}&idEdicte=12345")

    def test_reads_all_listing_pages_and_returns_union(self):
        calls = []
        pages = {
            0: {"totalPages": 2, "edictes": [{
                "id_edicte": "100", "titol": "Oferta de feina", "descripcio": "",
                "data_publicacio": "01/02/2026", "classificacions": [],
            }]},
            1: {"totalPages": 2, "edictes": [{
                "id_edicte": "101", "titol": "Aprovació inicial del pressupost", "descripcio": "",
                "data_publicacio": "03/02/2026", "classificacions": [],
            }]},
        }

        def fake_get(url, **kwargs):
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path == "/api/edictes":
                query = parse_qs(parsed.query)
                return json.dumps(pages[int(query["page"][0])]).encode()
            if parsed.path in ("/api/edictes/100", "/api/edictes/101"):
                return json.dumps({"documents": [], "adjunts": [], "referencies": []}).encode()
            if url == ADMIN_BOARD:
                return b"<html><title>Official page</title></html>"
            self.fail(f"Unexpected URL: {url}")

        result = self.adapter.read_anuncios(ADMIN_BOARD, get=fake_get)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"100", "101"})
        self.assertEqual(result.clicks, 1)
        self.assertTrue(result.truncated)  # Current eadministracio enumeration is unverified.
        page_requests = [u for u in calls if urlparse(u).path == "/api/edictes"]
        self.assertEqual(len(page_requests), 2)


if __name__ == "__main__":
    unittest.main()
