"""Deterministic tests for the Ricla Gestiona notice source."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://ricla.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str = "06/12/2026") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Publicación municipal</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


def more(url: str) -> str:
    return f'''<div class="more_results"><a href="#" onclick="wicketAjaxGet('{url}')">Mostrar más</a></div>'''


class RiclaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_converts_explicit_date(self) -> None:
        page = '<html>' + row("11111111-1111-4111-8111-111111111111", "Lista de candidatos a jurado") + '</html>'
        result = read_board(BOARD, delay_s=0, fetch=lambda request: page)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Lista de candidatos a jurado")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["url"], "https://ricla.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_pages_and_deduplicates_rows(self) -> None:
        first = '<html>' + row("11111111-1111-4111-8111-111111111111", "Aviso municipal") + more("?ajax=2") + '</html>'
        second = '<html>' + row("22222222-2222-4222-8222-222222222222", "Tasa municipal") + '</html>'
        responses = iter([first, second])
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, delay_s=0, fetch=fetch)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(requests), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Aviso municipal", "Tasa municipal"})


if __name__ == "__main__":
    unittest.main()
