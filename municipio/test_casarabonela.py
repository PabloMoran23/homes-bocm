"""Contract tests for the Casarabonela municipal capture."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://casarabonela.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">' + description + "</td>"
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class CasarabonelaAnnouncementTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo",
            "Empleo",
            "Selección de personal municipal",
        )
        notices = parse_rows(page, BOARD)
        self.assertEqual(len(notices), 1)
        notice = notices[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(
            notice["url"],
            "https://casarabonela.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reader_follows_additional_board_page(self) -> None:
        first = (
            _row("11111111-1111-4111-8111-111111111111", "Convocatoria", "Empleo", "Selección")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = _row("22222222-2222-4222-8222-222222222222", "Edicto", "Anuncios", "Exposición pública")
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            if request.full_url == BOARD:
                return first
            if request.full_url.endswith("/next-page"):
                return second
            self.fail(f"Unexpected page request: {request.full_url}")

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatoria", "Edicto"})


if __name__ == "__main__":
    unittest.main()
