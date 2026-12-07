import json
import unittest
from urllib.parse import parse_qs, urlparse
from urllib.request import Request

from municipio.adapters.castellvi_de_rosanes import (
    BOARD_URL,
    CastellviDeRosanesAyuntamientoAdapter,
    parse_page,
)


def entry(number, title=None):
    return {
        "id_edicte": f"806670005_{number}",
        "titol": title or f"ANUNCI MUNICIPAL {number}",
        "descripcio": "Publicació municipal",
        "data_publicacio": "2026-11-12",
        "data_retirada": "2026-12-24",
        "tags": ["ACTIU"],
        "classificacions": [
            {"concepte": "Matèries", "categoria": "Ocupació pública", "subcategoria": None},
            {"concepte": "Decret convocatòria", "categoria": "Interna", "subcategoria": "Personal"},
        ],
    }


class CastellviDeRosanesTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_preserves_original_metadata(self):
        payload = {"totalEdictes": 1, "edictes": [entry(123, "Convocatòria d'ocupació pública") ]}
        rows, total = parse_page(payload)
        self.assertEqual(total, 1)
        self.assertEqual(rows[0]["titulo"], "Convocatòria d'ocupació pública")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-12")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-24")
        self.assertEqual(rows[0]["categoria"], "Ocupació pública")
        self.assertEqual(rows[0]["procedimiento"], "Interna / Personal")
        self.assertEqual(rows[0]["id"], "etauler-806670005_123")

    def test_read_anuncios_follows_all_pages(self):
        adapter = CastellviDeRosanesAyuntamientoAdapter("castellvi-de-rosanes", {"user_agent": "tests"})
        calls = []

        def fake_fetch(request):
            url = urlparse(request.full_url)
            calls.append(url.path)
            if url.path.endswith("/edictes"):
                self.assertIsInstance(request, Request)
                self.assertEqual(json.loads(request.data)["state"], "0")
                page = int(parse_qs(url.query)["page"][0])
                records = [[entry(1), entry(2)], [entry(3)]][page]
                return json.dumps({"totalEdictes": 3, "edictes": records})
            if "/evidencia" in url.path:
                return "<evidence/>"
            if "/edictes/" in url.path:
                return json.dumps({"documents": [], "adjunts": [], "classificacions": [], "descripcio": "detalle"})
            self.fail(f"Unexpected URL {request.full_url}")

        result = adapter.read_anuncios(BOARD_URL, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls.count("/api/edictes"), 2)

    def test_repeated_page_reports_truncated(self):
        adapter = CastellviDeRosanesAyuntamientoAdapter("castellvi-de-rosanes")

        def fake_fetch(request):
            if urlparse(request.full_url).path.endswith("/edictes"):
                return json.dumps({"totalEdictes": 2, "edictes": [entry(1)]})
            if "/evidencia" in request.full_url:
                return "<evidence/>"
            return json.dumps({"documents": [], "adjunts": [], "classificacions": []})

        result = adapter.read_anuncios(BOARD_URL, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
