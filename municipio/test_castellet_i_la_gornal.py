import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.castellet_i_la_gornal import _record, read_board


def item(identifier, title, *, category="Sanitat", status="ACTIU"):
    return {
        "id_edicte": f"805810007_{identifier}", "titol": title,
        "descripcio": title + " descripció", "data_publicacio": "2026-11-25",
        "data_retirada": "2026-12-16", "tags": [status],
        "classificacions": [{"concepte": "Matèries", "categoria": category,
                             "subcategoria": None, "tipus": 2}],
    }


class CastelletILaGornalTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_metadata(self):
        source = item("7", "Avís de protecció i tinença responsable d'animals", category="Sanitat")
        source["titol"] = "Oferta pública (exp. RH-12/2026)"
        record = _record(source)
        self.assertEqual("Sanitat", record["categoria"])
        self.assertEqual("2026-11-25", record["fecha_publicacion"])
        self.assertEqual("805810007_7", record["documento_id"])
        self.assertTrue(record["url"].startswith("https://"))
        self.assertFalse(_record(source, None)["detalle_disponible"])
        self.assertEqual("RH-12/2026", record["expediente"])

    def test_reads_all_pages_and_deduplicates_by_stable_source_id(self):
        calls = []

        def fake(url, payload):
            parsed = urlparse(url)
            calls.append((parsed.path, parse_qs(parsed.query), payload))
            if parsed.path.endswith("/edictes"):
                page = int(parse_qs(parsed.query)["page"][0])
                if page == 0:
                    return {"totalPages": 2, "edictes": [item("10", "Reglament del servei", category="Normativa")]}
                return {"totalPages": 2, "edictes": [item("11", "Oferta de treball", category="Recursos Humans")]}
            identifier = parsed.path.rsplit("/", 1)[-1]
            return {"id_edicte": identifier, "classificacions": [], "documents": [], "adjunts": []}

        result = read_board(fetch_json=fake, page_size=1)
        self.assertEqual(2, len(result.anuncios))
        self.assertFalse(result.truncated)
        self.assertEqual(1, result.clicks)
        self.assertEqual({"etauler-castellet-i-la-gornal-805810007_10",
                          "etauler-castellet-i-la-gornal-805810007_11"},
                         {row["id"] for row in result.anuncios})
        list_requests = [c for c in calls if c[0] == "/api/edictes"]
        self.assertEqual(["0", "1"], [c[1]["page"][0] for c in list_requests])
        self.assertEqual("0", list_requests[0][2]["state"])

    def test_pagination_cap_marks_capture_truncated(self):
        def fake(url, payload):
            if urlparse(url).path.endswith("/edictes"):
                page = int(parse_qs(urlparse(url).query)["page"][0])
                return {"totalPages": 3, "edictes": [item(str(page), f"Avís {page}")]}
            return {"documents": [], "adjunts": []}

        result = read_board(fetch_json=fake, page_size=1, max_pages=2)
        self.assertEqual(2, len(result.anuncios))
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
