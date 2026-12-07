"""Deterministic tests for the Comillas Gestiona board contract."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://comillas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Tablón general</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class ComillasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_source_metadata(self):
        html = _row(
            "7e905fec-9f3b-4a25-b219-bba18b78d417",
            "Convocatoria de empleo temporal",
            "Bases para la bolsa de empleo de personal municipal",
        )
        [notice] = parse_rows(html, BOARD)
        self.assertEqual(notice["titulo"], "Convocatoria de empleo temporal")
        self.assertEqual(notice["descripcion"], "Bases para la bolsa de empleo de personal municipal")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Tablón general")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["url"], "https://comillas.sedelectronica.es/preview-document/7e905fec-9f3b-4a25-b219-bba18b78d417")

    def test_reader_follows_second_page_and_returns_deduplicated_union(self):
        first = (
            '<table>' + _row("7e905fec-9f3b-4a25-b219-bba18b78d417", "Aviso", "Uno") + '</table>'
            '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'/wicket/page\')">Más</a>'
        )
        second_row = _row("51ee10d7-2698-4a76-92b8-178981fb521c", "Oferta cultural", "Dos")
        response = (
            '<ajax-response><component id="table"><![CDATA[' + second_row + ']]></component>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else response

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso", "Oferta cultural"])


if __name__ == "__main__":
    unittest.main()
