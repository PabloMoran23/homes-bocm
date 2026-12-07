"""Deterministic contract tests for the Páramo del Sil Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://paramodelsil.sedelectronica.es/board/"
NOTICE_1 = '''<tr><td class="class_name">BANDO OCUPACIÓN ILEGAL VIA PUBLICA</td>
<td class="class_folderCode">64/2026</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">Bandos</td><td class="class_description">AVISO SOBRE OCUPACIÓN DE VÍA PÚBLICA</td>
<td class="class_dateFrom">03/12/2026</td>
<td><a href="/preview-document/11111111-1111-4111-8111-111111111111">Ver</a></td></tr>'''
NOTICE_2 = '''<tr><td class="class_name">ANUNCIO DE COBRANZA</td>
<td class="class_folderCode">592/2026</td><td class="class_folderName">Padrón Fiscal</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Edicto fiscal</td>
<td class="class_dateFrom">02/10/2026</td>
<td><a href="/preview-document/22222222-2222-4222-8222-222222222222">Ver</a></td></tr>'''


def _page(row: str, next_url: str | None) -> str:
    more = f'<a class="more_results" href="#" onclick="wicketAjaxGet(\'{next_url}\')">Mostrar más</a>' if next_url else ''
    return '<table><tbody>' + row + '</tbody></table>' + more


class ParamoDelSilBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        page = _page(NOTICE_1, None)

        result = read_board(BOARD, fetch=lambda request: page, delay_s=0, sleep=lambda _: None)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "BANDO OCUPACIÓN ILEGAL VIA PUBLICA")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["url"], "https://paramodelsil.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_follows_more_results_and_unions_all_pages(self):
        first = _page(NOTICE_1, "https://paramodelsil.sedelectronica.es/board/?ajax=next")
        second = _page(NOTICE_2, None)
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {
            "BANDO OCUPACIÓN ILEGAL VIA PUBLICA", "ANUNCIO DE COBRANZA"
        })


if __name__ == "__main__":
    unittest.main()
