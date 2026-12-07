"""Deterministic tests for Santiso's planning parser and shared Gestiona reader."""
from pathlib import Path
import tempfile
import unittest

from municipio.adapters.santiso import parse_planning_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class SantisoAdapterTests(unittest.TestCase):
    def test_planning_record_requires_official_municipal_link_and_has_no_inferred_date(self):
        html = '<a href="http://www.planeamentourbanistico.xunta.es/siotuga/inventario">PXOM</a>'
        rows = parse_planning_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "15079")
        self.assertEqual(rows[0]["fecha_aprob"], "2014-11-21")
        self.assertEqual(rows[0]["fecha_publicacion"], "2014-12-09")
        self.assertTrue(rows[0]["url_documento"].startswith("https://"))
        with self.assertRaises(ValueError):
            parse_planning_page("<p>PXOM</p>")

    def test_non_urbanism_notice_and_multiple_pages_are_read(self):
        first = '<table>' + _row("11111111-1111-4111-8111-111111111111", "Resolución de Alcaldía", "05/08/2025", "Anuncios") + '</table>'
        first += '''<div id="pager"><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = '<table>' + _row("22222222-2222-4222-8222-222222222222", "Bases de emprego", "06/08/2025", "Emprego Público") + '</table>'
        responses = iter([first, second])
        requests_seen = []

        def fetch(request):
            requests_seen.append(request.full_url)
            return next(responses)

        result = read_board("https://santiso.sedelectronica.gal/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2025-08-05")
        self.assertEqual(len(requests_seen), 2)
        self.assertIn("/next", requests_seen[1])


if __name__ == "__main__":
    unittest.main()
