import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.oliana import BOARD, ENS, parse_notice, read_board


class OlianaReaderTests(unittest.TestCase):
    def test_notice_preserves_non_urbanism_metadata_and_does_not_invent_dates(self):
        item = {
            "id_edicte": "abc-123",
            "titol": "Anunci d'aprovació de padrons fiscals",
            "descripcio": "Aprovació dels padrons municipals",
            "tags": ["ACTIU"],
            "data_publicacio": "2026-11-24",
            "data_retirada": None,
            "classificacions": [
                {"concepte": "Matèria", "categoria": "Recursos econòmics", "subcategoria": None, "tipus": 2},
                {"concepte": "Procedència", "categoria": "Interna", "subcategoria": "Hisenda", "tipus": 3},
            ],
        }
        row = parse_notice(item)
        self.assertEqual(row["titulo"], item["titol"])
        self.assertEqual(row["fecha_publicacion"], "2026-11-24")
        self.assertIsNone(row["fecha_fin"])
        self.assertIn("Recursos econòmics", row["categoria"])
        self.assertEqual(row["procedimiento"], "Interna / Hisenda")
        self.assertEqual(row["documento_id"], "abc-123")
        self.assertTrue(row["id"].startswith("oliana-etauler-"))

    def test_reads_every_page_of_active_and_historical_lists(self):
        calls = []
        active = [{"id_edicte": "active-1", "titol": "Concessió de subvenció", "tags": ["ACTIU"], "data_publicacio": "2026-01-02"}]
        historic_pages = [
            [{"id_edicte": "old-1", "titol": "Oferta d'ocupació", "tags": ["HISTORIC"], "data_publicacio": "2024-01-01"}],
            [{"id_edicte": "old-2", "titol": "Aprovació de padrons fiscals", "tags": ["HISTORIC"], "data_publicacio": "2024-01-02"}],
        ]

        def fake_fetch(url, data=None):
            parsed = urlparse(url)
            query = parse_qs(parsed.query)
            if parsed.path.endswith("/edictes"):
                body = __import__("json").loads(data)
                state = body["state"]
                page = int(query["page"][0])
                calls.append((state, page))
                rows = active if state == "1" else historic_pages[page]
                pages = 1 if state == "1" else 2
                return {"totalEdictes": len(rows), "totalPages": pages, "currentPage": page, "edictes": rows}
            notice_id = parsed.path.rsplit("/", 1)[-1]
            return {"classificacions": [], "documents": [], "adjunts": [], "referencies": [], "id_edicte": notice_id}

        result = read_board(BOARD, fetch_json=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.board_url, BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"active-1", "old-1", "old-2"})
        self.assertIn(("1", 0), calls)
        self.assertIn(("2", 0), calls)
        self.assertIn(("2", 1), calls)
        self.assertEqual(next(row for row in result.anuncios if row["documento_id"] == "old-2")["titulo"], "Aprovació de padrons fiscals")

    def test_detail_evidence_link_is_official_and_absolute(self):
        row = parse_notice(
            {"id_edicte": "501", "titol": "Notice", "data_publicacio": "18/05/2025"},
            {"documents": [{"uuidEdicte": "doc-uuid"}], "adjunts": [], "referencies": []},
        )
        self.assertEqual(row["fecha_publicacion"], "2025-05-18")
        self.assertEqual(row["url_evidencia"], f"https://tauler.seu-e.cat/api/edictes/501/evidencia?ens={ENS}")


if __name__ == "__main__":
    unittest.main()
