from __future__ import annotations

import re
import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.sant_joan_de_les_abadesses import (
    BOARD_URL,
    SantJoanDeLesAbadessesAdapter,
    _iso,
)


def _row(doc_id: str, title: str, category: str, date: str) -> dict:
    return {
        "id_edicte": doc_id,
        "titol": title,
        "descripcio": title,
        "tags": ["HISTORIC"],
        "data_publicacio": date,
        "data_retirada": "2026-03-01",
        "classificacions": [
            {"concepte": "Matèries", "categoria": category, "subcategoria": None}
        ],
    }


class SantJoanBoardTests(unittest.TestCase):
    def test_explicit_dates_from_rpuc_are_normalized(self):
        self.assertEqual(_iso("2010-10-15 00:00:00.0"), "2010-10-15")
        self.assertIsNone(_iso(None))

    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        pages = {
            0: {
                "totalEdictes": 2,
                "edictes": [_row("1716740003_1", "Borsa de treball de consergeria", "Recursos Humans", "2026-02-02")],
            },
            1: {
                "totalEdictes": 2,
                "edictes": [_row("1716740003_2", "Aprovació inicial del POUM", "Urbanisme", "2026-02-03")],
            },
        }
        visited: list[int] = []

        def fake_fetch(url: str, **kwargs):
            parsed = urlparse(url)
            if "/edictes/" in parsed.path:
                doc_id = parsed.path.rsplit("/", 1)[-1]
                return {"id_edicte": doc_id, "documents": [], "adjunts": []}
            page = int(parse_qs(parsed.query)["page"][0])
            visited.append(page)
            return pages[page]

        adapter = SantJoanDeLesAbadessesAdapter(
            "sant-joan-de-les-abadesses", config={"legacy_archive_unavailable": False}
        )
        result = adapter.read_anuncios(BOARD_URL, fetch_json=fake_fetch)

        self.assertEqual(visited, [0, 1])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        non_urban = next(row for row in result.anuncios if row["documento_id"].endswith("_1"))
        self.assertEqual(non_urban["titulo"], "Borsa de treball de consergeria")
        self.assertEqual(non_urban["categoria"], "Matèries / Recursos Humans")
        self.assertEqual(non_urban["fecha_publicacion"], "2026-02-02")
        self.assertTrue(re.fullmatch(r"aoc-etau-[0-9a-f]{24}", non_urban["id"]))
        self.assertIn("idEdicte=1716740003_1", non_urban["url"])

    def test_page_cap_marks_capture_truncated(self):
        def fake_fetch(url: str, **kwargs):
            parsed = urlparse(url)
            if "/edictes/" in parsed.path:
                return {"documents": [], "adjunts": []}
            page = int(parse_qs(parsed.query)["page"][0])
            return {"totalEdictes": 3, "edictes": [_row(f"1716740003_{page}", f"Notice {page}", "Altres", "2026-02-02")]}

        adapter = SantJoanDeLesAbadessesAdapter(
            "sant-joan-de-les-abadesses", config={"legacy_archive_unavailable": False}
        )
        result = adapter.read_anuncios(BOARD_URL, fetch_json=fake_fetch, max_pages=2)
        self.assertEqual(result.clicks, 2)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 2)


if __name__ == "__main__":
    unittest.main()
