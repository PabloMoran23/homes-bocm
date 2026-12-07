"""Deterministic tests for Fabara's all-category Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://fabara.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">EX-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicación de prueba</td>'
        '<td class="class_dateFrom">' + published + '</td></tr>'
    )


class FabaraNoticeTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo", "05/11/2026")
        result = read_board(BOARD, fetch=lambda request: html, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-05")
        self.assertEqual(notice["url"], "https://fabara.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertFalse(result.truncated)

    def test_reads_second_page_and_deduplicates(self):
        first_row = _row("11111111-1111-4111-8111-111111111111", "Bando", "Anuncios", "05/11/2026")
        second_row = _row("22222222-2222-4222-8222-222222222222", "Bases de ayuda", "Subvenciones", "06/11/2026")
        first_page = (
            first_row
            + '<a id="pager" class="more_results" href="#" '
            + 'onclick="wicketAjaxGet(\'/more\')">Mostrar más</a>'
        )
        responses = iter((first_page, "<ajax-response><component><![CDATA[" + second_row + "]]></component></ajax-response>"))
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([a["titulo"] for a in result.anuncios], ["Bando", "Bases de ayuda"])
        self.assertEqual(result.anuncios[1]["categoria"], "Subvenciones")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
