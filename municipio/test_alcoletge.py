"""Regression tests for the Alcoletge Gestiona board configuration."""
import unittest
from urllib.request import Request

from municipio.adapters.alcoletge import AlcoletgeAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://alcoletge.eadministracio.cat/board/"


def row(doc_id, title, date):
    return f'''<tr><td class="class_name"><a href="https://alcoletge.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td><td class="class_dateFrom">{date}</td></tr>'''


class AlcoletgeBoardTests(unittest.TestCase):
    def test_extracts_non_urbanism_notice_and_source_metadata(self):
        html = "<table>" + row("11111111-1111-4111-8111-111111111111", "Nomenament funcionari", "30/11/2026") + "</table>"
        notices = parse_rows(html, BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "Nomenament funcionari")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-11-30")
        self.assertIn("preview-document/11111111", notices[0]["url"])

    def test_reads_all_pages_and_deduplicates(self):
        first = '<div class="board">' + row("11111111-1111-4111-8111-111111111111", "Anunci laboral", "30/11/2026") + "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next-1')\">Més</a></div>"
        second = '<div class="board">' + row("22222222-2222-4222-8222-222222222222", "Aprovació d'ordenança", "29/11/2026") + "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next-2')\">Més</a></div>"
        third = '<div class="board">' + row("22222222-2222-4222-8222-222222222222", "Aprovació d'ordenança", "29/11/2026") + row("33333333-3333-4333-8333-333333333333", "Convocatòria pública", "28/11/2026") + '</div>'
        pages = [first, second, third]
        urls = []

        def fetch(request: Request):
            urls.append(request.full_url)
            if len(urls) > len(pages):
                raise AssertionError("unexpected extra page")
            return pages[len(urls) - 1]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(urls), 3)

    def test_intermediate_page_failure_returns_recovered_rows_as_truncated(self):
        first = '<div class="board">' + row("11111111-1111-4111-8111-111111111111", "Nomenament funcionari", "30/11/2026") + '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Més</a></div>'
        calls = 0

        def fetch(request: Request):
            nonlocal calls
            calls += 1
            if calls == 1:
                return first
            raise TimeoutError("intermediate page unavailable")

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Nomenament funcionari")
        self.assertEqual(result.clicks, 0)
        self.assertTrue(result.truncated)

    def test_edictes_archive_includes_non_urbanism_notice(self):
        page = '''<html><div id="content-core">
          <a href="edicte-nomenament-funcionari.pdf/view">EDICTE Nomenament de funcionari en pràctiques.</a>
          <a href="https://www.alcoletge.cat/ajuntament/edictes/ordenanca.pdf/view">Aprovació d'ordenança</a>
        </div></html>'''
        notices = AlcoletgeAyuntamientoAdapter.parse_edictes(page)
        self.assertEqual(len(notices), 2)
        self.assertIn("Nomenament de funcionari", notices[0]["titulo"])
        self.assertTrue(notices[0]["url"].startswith("https://www.alcoletge.cat/ajuntament/edictes/"))


if __name__ == "__main__":
    unittest.main()
