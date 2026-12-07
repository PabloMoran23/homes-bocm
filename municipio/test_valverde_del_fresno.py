from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.valverde_del_fresno import parse_archive_page
from municipio.gestiona_board import read_board


class ValverdeDelFresnoAdapterTests(unittest.TestCase):
    def test_archive_parser_keeps_non_urbanism_notice_and_absolute_url(self):
        page = '''<div class="card card-horizontal">
          <a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/123">
          ANUNCIO DE LICITACIÓN DE SERVICIOS</a></div>'''
        rows, next_pages = parse_archive_page(page)
        self.assertEqual(next_pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["title"], "ANUNCIO DE LICITACIÓN DE SERVICIOS")
        self.assertEqual(rows[0]["url"], "https://www.valverdedelfresno.es/tablon-de-anuncios/-/asset_publisher/x/content/id/123")

    def test_gestiona_reader_visits_next_page_and_keeps_all_categories(self):
        first = '''<table><tr><td class="class_name"><a href="https://sede.test/preview-document/11111111-1111-4111-8111-111111111111">Anuncio de licitación de servicios</a></td><td class="class_boardCategory">Anuncios</td></tr></table>
          <div class="more_results" id="pager"><a onclick="wicketAjaxGet('/next-page')">Mostrar más</a></div>'''
        second = '''<table><tr><td class="class_name"><a href="https://sede.test/preview-document/22222222-2222-4222-8222-222222222222">Aprobación inicial del plan general</a></td><td class="class_boardCategory">Urbanismo</td></tr></table>'''
        visited: list[str] = []

        def fake_fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board("https://sede.test/board/", fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(visited, ["https://sede.test/board/", "https://sede.test/next-page"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Anuncio de licitación de servicios")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación inicial del plan general")


if __name__ == "__main__":
    unittest.main()
