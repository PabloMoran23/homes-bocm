import json
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.santa_barbara import BOARD_URL, parse_page, read_etailer


def item(doc_id, title, *, category="Població / Padró d'habitants", date="2026-03-01"):
    return {"id_edicte": doc_id, "titol": title, "descripcio": "Source description",
            "data_publicacio": date, "data_retirada": "2026-03-08",
            "tags": ["HISTORIC"], "classificacions": [
                {"concepte": "Matèries", "categoria": category, "subcategoria": None}]}


class SantaBarbaraTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        rows = parse_page({"edictes": [item("77", "Baixa del padró", date="2026-03-01")]})
        self.assertEqual(len(rows), 1)
        self.assertIn("Padró", rows[0]["categoria"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-01")
        self.assertEqual(rows[0]["estado_original"], "HISTORIC")
        self.assertEqual(rows[0]["documento_id"], "77")

    def test_all_pages_are_combined_and_deduplicated(self):
        pages = [
            {"totalEdictes": 2, "edictes": [item("1", "Aviso municipal")]},
            {"totalEdictes": 2, "edictes": [item("2", "Aprobación presupuestaria", category="Hisenda") ]},
        ]
        seen = []
        def fake_fetch(request):
            if "/api/edictes/" in request.full_url:
                if "/evidencia?" in request.full_url:
                    return b'<Evidencia><Parametre nom="EXPEDIENT">TEST-42</Parametre></Evidencia>'
                return b'{"documents":[],"adjunts":[]}'
            page = int(parse_qs(urlparse(request.full_url).query)["page"][0])
            self.assertEqual(json.loads(request.data)["state"], "0")
            seen.append(page)
            return json.dumps(pages[page]).encode()
        result = read_etailer(BOARD_URL, fetch=fake_fetch, page_size=1)
        self.assertEqual(seen, [0, 1])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)
        self.assertEqual(result.anuncios[0]["expediente"], "TEST-42")


if __name__ == "__main__":
    unittest.main()
