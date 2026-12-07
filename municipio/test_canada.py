from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://canyada.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str, *, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción de prueba</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class CanadaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_metadata(self):
        page = row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de subvención para actividades",
            "04/12/2026",
            category="Ayudas y Subvenciones",
        )
        record, = parse_rows(page, BOARD)
        self.assertEqual(record["titulo"], "Convocatoria de subvención para actividades")
        self.assertEqual(record["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(record["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(record["fecha_publicacion"], "2026-12-04")
        self.assertEqual(record["expediente"], "12/2026")
        self.assertTrue(record["url"].startswith("https://canyada.sedelectronica.es/preview-document/"))

    def test_reader_follows_next_page_and_deduplicates(self):
        first = (
            row("11111111-1111-4111-8111-111111111111", "Subvenciones municipales", "01/12/2026")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Mostrar más</a>'
        )
        second = row("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "02/12/2026")
        responses = {BOARD: first, "https://canyada.sedelectronica.es/page-two": second}
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return responses[request.full_url]

        result = read_board(BOARD, max_clicks=4, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [BOARD, "https://canyada.sedelectronica.es/page-two"])
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Subvenciones municipales", "Bando de fiestas"})


if __name__ == "__main__":
    unittest.main()
