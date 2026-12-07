"""Deterministic parser and pagination coverage for Benamargosa's board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://benamargosa.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><span>{title}</span></td>
<td class="class_folderCode"><span>EXP-1</span></td>
<td class="class_folderName"><span>Procedimiento genérico</span></td>
<td class="class_boardCategory"><span>{category}</span></td>
<td class="class_description"><span>Aviso público</span></td>
<td class="class_dateFrom"><span>{date}</span></td>
<td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


def _more(url: str) -> str:
    return f'<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'{url}\')">Mostrar más</button></div>'


class BenamargosaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        doc_id = "a7c99c8d-253c-4eae-b32f-89ec45dc8a78"
        page = _row(doc_id, "Comunicación de la convocatoria", "Bandos", "01/12/2026")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_id"], doc_id)
        self.assertEqual(rows[0]["titulo"], "Comunicación de la convocatoria")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["url"], "https://benamargosa.sedelectronica.es/preview-document/" + doc_id)

    def test_reader_follows_all_pages_and_deduplicates(self):
        first = _row("00000000-0000-0000-0000-000000000001", "Convocatoria", "Bandos", "01/12/2026")
        second = _row("00000000-0000-0000-0000-000000000002", "Aviso de cobranza", "Anuncios", "30/11/2026")
        third = _row("00000000-0000-0000-0000-000000000003", "Acta", "Empleo Público", "03/12/2026")
        responses = iter([
            f"<table>{first}</table>" + _more("../?page=2"),
            f"<ajax-response><component id='results'><![CDATA[<table>{second}</table>" + _more("../?page=3") + " ]]></component></ajax-response>",
            f"<ajax-response><component id='results'><![CDATA[<table>{second}{third}</table>]]></component></ajax-response>",
        ])

        def fetch(request: Request) -> str:
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {
            "00000000-0000-0000-0000-000000000001",
            "00000000-0000-0000-0000-000000000002",
            "00000000-0000-0000-0000-000000000003",
        })


if __name__ == "__main__":
    unittest.main()
