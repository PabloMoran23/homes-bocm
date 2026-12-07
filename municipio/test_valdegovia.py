import unittest
from unittest.mock import patch

from municipio.adapters.valdegovia import BOARD_URL, ValdegoviaAyuntamientoAdapter, parse_page


PAGE_ONE = '''<html><table><tr><th>Fecha</th><th>descripción</th><th>Descarga</th></tr>
<tr><td>12-03-2025</td><td>Convocatoria de empleo público</td><td><a href="/images/pdf/empleo.pdf">PDF</a></td></tr>
<tr><td>01-03-2025</td><td>Clausura de instalación municipal</td><td><a href="/images/pdf/aviso.pdf">PDF</a></td></tr></table>
<a href="/es/anuncios?start=20">Siguiente</a></html>'''
PAGE_TWO = '''<html><table><tr><th>Fecha</th><th>descripción</th><th>Descarga</th></tr>
<tr><td>28-02-2025</td><td>Ordenanza fiscal</td><td><a href="/images/pdf/ordenanza.pdf">PDF</a></td></tr></table></html>'''


class FakeResponse:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.visited = []

    def get(self, url, **kwargs):
        self.visited.append(url)
        return FakeResponse(url, PAGE_ONE if "start=" not in url else PAGE_TWO)


class ValdegoviaAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_documented_date(self):
        rows, next_url = parse_page(PAGE_ONE, BOARD_URL)
        self.assertEqual(len(rows), 2)
        notice = rows[1]
        self.assertEqual(notice["titulo"], "Clausura de instalación municipal")
        self.assertEqual(notice["fecha_publicacion"], "2025-03-01")
        self.assertEqual(notice["adjuntos"][0]["url"], "https://valdegovia.eus/images/pdf/aviso.pdf")
        self.assertEqual(next_url, "https://valdegovia.eus/es/anuncios?start=20")

    def test_reader_visits_all_pages_and_deduplicates(self):
        session = FakeSession()
        adapter = ValdegoviaAyuntamientoAdapter("valdegovia")
        with patch("municipio.adapters.valdegovia.requests.Session", return_value=session):
            result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(len(session.visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatoria de empleo público", "Clausura de instalación municipal", "Ordenanza fiscal"
        ])

    def test_parser_ignores_placeholder_homepage_link(self):
        html = '''<table><tr><td>30-11-2021</td><td>Acuerdo municipal</td><td><a href="/">Descarga</a></td></tr></table>'''
        rows, _ = parse_page(html, BOARD_URL)
        self.assertEqual(rows[0]["adjuntos"], [])
        self.assertNotIn("archivo", rows[0])


if __name__ == "__main__":
    unittest.main()
