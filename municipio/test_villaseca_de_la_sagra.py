"""Deterministic tests for Villaseca's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://villasecadelasagra.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str = "01/12/2026") -> str:
    return f'''<tr><td class="class_name"><a href="https://villasecadelasagra.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class VillasecaDeLaSagraNoticeTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_metadata(self):
        page = '<table>' + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público", "Empleo", "04/12/2026") + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["url"], "https://villasecadelasagra.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = '<table>' + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo") + '</table>' + '''
        <a class="more_results" onclick="wicketAjaxGet('../?page=2',null,null)">Mostrar más</a>'''
        second = '<ajax-response><component id="rows"><![CDATA[' + '<table>' + _row("22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto", "Hacienda") + '</table>' + ']]></component></ajax-response>'
        seen: list[str] = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Empleo", "Hacienda"})


if __name__ == "__main__":
    unittest.main()
