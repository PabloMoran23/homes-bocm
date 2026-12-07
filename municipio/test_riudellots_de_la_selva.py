import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.riudellots_de_la_selva import (
    BOARD_URL,
    RiudellotsDeLaSelvaAyuntamientoAdapter,
    parse_listing,
)


def entry(identifier, title, *, category, procedure, published):
    return {
        "id_edicte": f"1715010007_{identifier}",
        "titol": title,
        "descripcio": f"Descripció de {title}",
        "tags": ["ACTIU"],
        "classificacions": [
            {"concepte": "Matèries", "categoria": category, "subcategoria": None, "tipus": 2},
            {"concepte": "Procedència", "categoria": procedure, "subcategoria": None, "tipus": 3},
        ],
        "data_publicacio": published,
        "data_retirada": None,
    }


class RiudellotsBoardTests(unittest.TestCase):
    def setUp(self):
        self.adapter = RiudellotsDeLaSelvaAyuntamientoAdapter(
            "riudellots-de-la-selva", {"board_id": "1715010007"},
            "https://seu-e.cat/ca/web/riudellotsdelaselva",
        )

    def test_parser_keeps_non_urbanism_notice_and_original_classification(self):
        notice = entry("45", "Convocatòria de plaça d'administratiu", category="Personal", procedure="Organismes municipals", published="2026-11-03")
        parsed = parse_listing({"edictes": [notice]})[0]
        self.assertEqual(parsed["titulo"], notice["titol"])
        self.assertEqual(parsed["categoria"], "Personal")
        self.assertIsNone(parsed["procedimiento"])
        self.assertEqual(parsed["fecha_publicacion"], "2026-11-03")
        self.assertEqual(parsed["clasificaciones_originales"][0]["categoria"], "Personal")
        self.assertTrue(parsed["url"].startswith("https://"))

    def test_reader_visits_all_pages_and_deduplicates_by_official_document_id(self):
        pages = {
            0: {
                "currentPage": 0, "totalPages": 2, "totalEdictes": 2,
                "edictes": [entry("100", "Bases subvenció", category="Subvencions", procedure="Organismes municipals", published="2026-10-12")],
            },
            1: {
                "currentPage": 1, "totalPages": 2, "totalEdictes": 2,
                "edictes": [entry("101", "Aprovació inicial planejament", category="Urbanisme", procedure="Organismes municipals", published="2026-10-11")],
            },
        }
        visited = []

        def fake_fetch(url, **_kwargs):
            query = parse_qs(urlparse(url).query)
            page = int(query["page"][0])
            visited.append(page)
            return pages[page]

        result = self.adapter.read_anuncios(BOARD_URL, fetch_json=fake_fetch)
        self.assertEqual(visited, [0, 1])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["1715010007_100", "1715010007_101"])

    def test_failed_middle_page_marks_result_truncated(self):
        def fake_fetch(url, **_kwargs):
            page = int(parse_qs(urlparse(url).query)["page"][0])
            if page == 1:
                raise OSError("temporary board failure")
            return {
                "currentPage": 0, "totalPages": 2, "totalEdictes": 2,
                "edictes": [entry("100", "Bases", category="Contractació", procedure="Organismes municipals", published=None)],
            }

        result = self.adapter.read_anuncios(BOARD_URL, fetch_json=fake_fetch)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
