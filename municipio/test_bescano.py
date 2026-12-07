from __future__ import annotations

import unittest

from municipio.adapters.bescano import ARCHIVE_URL, BescanoAdapter, parse_archive_page


def item(url: str, title: str, detail: str) -> str:
    return (
        '<div class="hungryfeed_item">'
        f'<div class="hungryfeed_item_title"><a href="{url}">{title}</a></div>'
        f'<div class="hungryfeed_item_description">{detail}</div></div>'
    )


class BescanóParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_stable_id(self) -> None:
        doc = item(
            "https://ssl4.ddgi.cat/bopV1/pdf/2026/230/2026230010428.pdf",
            "AJUNTAMENT DE BESCANÓ - Convocatòria plaça administrativa",
            "Exercici: 2026 Bop: 230-0 Edicte: 10428",
        )
        rows, next_url = parse_archive_page(doc, "https://bescano.cat/edictes/")
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        adapter = BescanoAdapter("bescano")
        adapter.config["fetch_text"] = lambda _: doc
        result = adapter.read_anuncios("https://bescano.cat/edictes/")
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["fecha_publicacion"], None)
        self.assertEqual(notice["expediente"], "10428")
        self.assertIn("Convocatòria", notice["titulo"])
        self.assertTrue(notice["id"].startswith("bescano-bop-"))
        self.assertTrue(result.truncated)  # formal AOC board remains a separate coverage gap

    def test_follows_all_archive_pages_and_deduplicates(self) -> None:
        first = item("/doc/1.pdf", "AJUNTAMENT DE BESCANÓ - Avís", "Edicte: 1") + '<a rel="next" href="?page=2">Next</a>'
        second = item("/doc/2.pdf", "AJUNTAMENT DE BESCANÓ - Subvenció", "Edicte: 2")
        documents = {ARCHIVE_URL: first, ARCHIVE_URL + "?page=2": second}
        calls: list[str] = []

        def fake(url: str) -> str:
            calls.append(url)
            return documents[url]

        adapter = BescanoAdapter("bescano", {"fetch_text": fake})
        result = adapter.read_anuncios("https://tauler.seu-e.cat/inici?idEns=1702090004")
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
