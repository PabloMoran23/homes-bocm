"""Deterministic tests for the Torreblascopedro Gestiona notice source."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://torreblascopedro.sedelectronica.es/board/"
DOC1 = "11111111-1111-4111-8111-111111111111"
DOC2 = "22222222-2222-4222-8222-222222222222"


def row(doc_id: str, title: str, category: str = "", description: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Actuación municipal</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">' + description + "</td>"
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/board/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class TorreblascopedroBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notices_and_source_metadata(self):
        page = row(DOC1, "Acta de selección Albañil - Oficial Primera", "Empleo", "Programa Impulsa-T")
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Acta de selección Albañil - Oficial Primera")
        self.assertEqual(record["categoria"], "Empleo")
        self.assertEqual(record["descripcion"], "Programa Impulsa-T")
        self.assertEqual(record["fecha_publicacion"], "2026-12-02")
        self.assertEqual(record["url"], BOARD.rstrip("/") + "/preview-document/" + DOC1)

    def test_reader_follows_wicket_pagination_and_unions_rows(self):
        first = (
            "<html>" + row(DOC1, "Edicto expediente de dominio", "Otros")
            + "<a class=\"more_results\" onclick=\"wicketAjaxGet('/board/page2')\">Más publicaciones</a>"
            + "</html>"
        )
        second = '<ajax-response><component id="rows"><![CDATA[' + row(DOC2, "Bases mercado nocturno", "Cultura") + "]]></component></ajax-response>"
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Edicto expediente de dominio", "Bases mercado nocturno"])
        self.assertEqual(requests, [BOARD, "https://torreblascopedro.sedelectronica.es/board/page2"])


if __name__ == "__main__":
    unittest.main()
