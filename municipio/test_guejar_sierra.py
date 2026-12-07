"""Deterministic tests for the Güéjar Sierra municipal source setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.guejar_sierra import GuejarSierraAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, expediente: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + expediente + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/board/preview-document/' + document_id + '">Ver</a></td></tr>'
    )


class GuejarSierraBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        board = "https://guejarsierra.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo", "EXP-1")
            + '</tbody></table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/page-2\')">Mostrar más</a>'
        )
        second = (
            '<table><tbody>'
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del plan", "Urbanismo", "EXP-2")
            + '</tbody></table>'
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de empleo")
        self.assertEqual(employment["categoria"], "Empleo")
        self.assertEqual(employment["expediente"], "EXP-1")
        self.assertTrue(employment["id"].startswith("gestiona-"))

    def test_parses_official_non_urbanism_bando_archive_and_attachment(self):
        page = '''<div class="content-generica"><div class="wp-block-file">
          <a href="https://www.guejarsierra.es/wp-content/uploads/2022/03/bando-de-colmenas-2022.pdf">BANDO APROVECHAMIENTO DE COLMENAS</a>
          <a class="wp-block-file__button" href="https://www.guejarsierra.es/wp-content/uploads/2022/03/bando-de-colmenas-2022.pdf">Descarga</a>
        </div></div>'''
        rows = GuejarSierraAyuntamientoAdapter.parse_bandos(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.guejarsierra.es/wp-content/uploads/2022/03/bando-de-colmenas-2022.pdf")
        self.assertTrue(rows[0]["id"].startswith("guejarsierra-bando-"))


if __name__ == "__main__":
    unittest.main()
