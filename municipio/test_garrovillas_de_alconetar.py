from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://garrovillasdealconetar.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderName">'
        + procedure
        + '</td><td class="class_boardCategory">Anuncios</td>'
        '<td class="class_dateFrom">'
        + date
        + "</td></tr>"
    )


class GarrovillasBoardTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_is_retained(self):
        page = row(
            "a5a9539a-990b-4d57-abcf-a9b502e9458d",
            "BOLSA DE EMPLEO OSM_2026",
            "Selecciones de Personal y Provisiones de Puestos",
            "10/11/2026",
        )
        result = parse_rows(page, BOARD)
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["titulo"], "BOLSA DE EMPLEO OSM_2026")
        self.assertEqual(result[0]["procedimiento"], "Selecciones de Personal y Provisiones de Puestos")
        self.assertEqual(result[0]["categoria"], "Anuncios")
        self.assertEqual(result[0]["fecha_publicacion"], "2026-11-10")
        self.assertTrue(result[0]["url"].startswith("https://"))

    def test_reader_follows_additional_page(self):
        first = (
            row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios", "01/02/2026")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = row(
            "22222222-2222-4222-8222-222222222222",
            "Información pública",
            "Información Pública",
            "02/02/2026",
        )
        pages = [first, second]
        requests_seen: list[urllib.request.Request] = []

        def fetch(request: urllib.request.Request) -> str:
            requests_seen.append(request)
            return pages.pop(0)

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Información pública")
        self.assertEqual(len(requests_seen), 2)
        self.assertIn("/next", requests_seen[1].full_url)


if __name__ == "__main__":
    unittest.main()
