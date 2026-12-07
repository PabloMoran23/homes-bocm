"""Deterministic contract tests for the Hormigos Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://hormigos.sedelectronica.es/board/"
DOC_A = "11111111-1111-4111-8111-111111111111"
DOC_B = "22222222-2222-4222-8222-222222222222"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">143/2026</td>'
        '<td class="class_folderName">Certificados o Informes</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Programa municipal</td>'
        '<td class="class_dateFrom">' + date + '</td></tr>'
    )


class HormigosBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_fields(self) -> None:
        page = (
            '<html><body><table><tbody>'
            + _row(DOC_A, "BANDO PROGRAMA COMIDA A DOMICILIO", "Bandos", "31/08/2026")
            + '</tbody></table><span>AdvertisementBoardListPanel</span></body></html>'
        )
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "BANDO PROGRAMA COMIDA A DOMICILIO")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["procedimiento"], "Certificados o Informes")
        self.assertEqual(notice["fecha_publicacion"], "2026-08-31")
        self.assertEqual(notice["url"], "https://hormigos.sedelectronica.es/preview-document/" + DOC_A)

    def test_reader_follows_a_second_page(self) -> None:
        first = (
            '<html><table><tbody>'
            + _row(DOC_A, "BANDO MUNICIPAL", "Bandos", "31/08/2026")
            + '</tbody></table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/board?cursor=next\')">Mostrar más</a></html>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA['
            '<table><tbody>' + _row(DOC_B, "Anuncio de contratación", "Anuncios", "01/09/2026")
            + '</tbody></table>'
            ']]></component></ajax-response>'
        )
        visited: list[str] = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("/board?cursor=next", visited[1])
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {DOC_A, DOC_B})


if __name__ == "__main__":
    unittest.main()
