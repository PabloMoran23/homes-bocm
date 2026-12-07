from __future__ import annotations

import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.karrantza_harana import (
    BOARD_URL,
    PGOU_PHASES,
    KarrantzaHaranaAyuntamientoAdapter,
    parse_listing,
)


def listing_page(page: int, total: int, titles: list[str]) -> str:
    start = (page - 1) * 10 + 1
    end = min(start + len(titles) - 1, total)
    items = []
    for offset, title in enumerate(titles):
        uid = start + offset
        items.append(
            '<table class="linkitem item"><tr><td class="CSPFileName">'
            f'<a href="https://www.karrantza.org/es-ES/Ayuntamiento/Bandos/Documents/doc-{uid}.pdf">'
            f'{title} (PDF 12KB)</a></td></tr></table>'
        )
    return (
        '<main><div>Listado de anuncios, bandos y edictos</div>'
        f'<div>Resultados {start} - {end} de {total}</div>'
        + "".join(items)
        + "</main>"
    )


class KarrantzaHaranaAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urban_notice_without_invented_metadata(self):
        html = listing_page(1, 1, ["Bando sobre el suministro de agua"])
        rows, total, start, end = parse_listing(html, BOARD_URL)
        self.assertEqual((total, start, end), (1, 1, 1))
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "Bando sobre el suministro de agua")
        self.assertEqual(notice["url"], "https://www.karrantza.org/es-ES/Ayuntamiento/Bandos/Documents/doc-1.pdf")
        self.assertEqual(notice["adjuntos"][0]["url"], notice["url"])
        self.assertNotIn("fecha_publicacion", notice)
        self.assertNotIn("categoria", notice)

    def test_reader_visits_every_archive_page_and_unions_all_subjects(self):
        first_titles = [f"Aviso municipal {n}" for n in range(1, 11)]
        second_titles = ["Bando de fiestas del barrio"]
        pages = {
            1: listing_page(1, 11, first_titles),
            2: listing_page(2, 11, second_titles),
        }
        visited: list[int] = []

        def fake_fetch(url: str) -> str:
            page_number = int(parse_qs(urlparse(url).query)["page"][0])
            visited.append(page_number)
            return pages[page_number]

        result = KarrantzaHaranaAyuntamientoAdapter("karrantza-harana").read_anuncios(
            BOARD_URL, fetch=fake_fetch
        )
        self.assertEqual(visited, [1, 2])
        self.assertEqual(len(result.anuncios), 11)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Bando de fiestas del barrio", {row["titulo"] for row in result.anuncios})

    def test_intermediate_page_failure_marks_partial_capture(self):
        def fake_fetch(url: str) -> str:
            page_number = int(parse_qs(urlparse(url).query)["page"][0])
            if page_number == 1:
                return listing_page(1, 11, [f"Aviso {n}" for n in range(1, 11)])
            raise OSError("temporary failure")

        result = KarrantzaHaranaAyuntamientoAdapter("karrantza-harana").read_anuncios(
            BOARD_URL, fetch=fake_fetch
        )
        self.assertEqual(len(result.anuncios), 10)
        self.assertTrue(result.truncated)

    def test_planning_inventory_preserves_all_official_phase_links(self):
        links = "".join(
            f'<a href="{path}">{label}</a>' for label, path in PGOU_PHASES.items()
        )
        rows = KarrantzaHaranaAyuntamientoAdapter.parse_planning_inventory(
            f'<main id="main-content">{links}</main>'
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "48022")
        self.assertEqual([doc["titulo"] for doc in rows[0]["documentos"]], list(PGOU_PHASES))
        self.assertNotIn("fecha_publicacion", rows[0])


if __name__ == "__main__":
    unittest.main()
