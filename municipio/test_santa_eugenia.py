"""Deterministic tests for Santa Eugènia's shared Gestiona capture setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://ajsantaeugenia.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://ajsantaeugenia.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Anuncis municipals</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Published notice</td>
<td class="class_dateFrom">05/12/2026</td></tr>'''


class SantaEugeniaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self):
        page = '<table class="AdvertisementBoardListPanel">' + _row(
            "11111111-1111-4111-8111-111111111111", "Convocatòria de ple", "Anuncis"
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncis")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-05")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://"))
        self.assertFalse(result.truncated)

    def test_reads_next_wicket_page(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatòria de ple", "Anuncis")
            + '</table><div id="idpager"><a class="more_results" '
            'onclick="wicketAjaxGet(\'../?page=2\',null,null)" href="#">Més</a></div>'
        )
        second = (
            '<ajax-response><component id="id10"><![CDATA[<table>'
            + _row("22222222-2222-4222-8222-222222222222", "Oferta d'ocupació", "Ocupació pública")
            + "</table>]]></component></ajax-response>"
        )
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Ocupació pública")


if __name__ == "__main__":
    unittest.main()
