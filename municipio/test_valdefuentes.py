import unittest
from unittest.mock import patch

from municipio.adapters.valdefuentes import MIRROR, ValdefuentesAyuntamientoAdapter, parse_mirror_page, parse_sitex_registry
from municipio.gestiona_board import BoardResult


class _Response:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    headers = {}

    def __init__(self, pages):
        self.pages = pages
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        return _Response(url, self.pages[url])


class ValdefuentesAdapterTests(unittest.TestCase):
    def test_archive_keeps_non_urbanism_notice_and_explicit_date(self):
        html = '''<html><body><div class="card">
          <span>miércoles, 18 noviembre 2026</span>
          <a class="card-title" title="Ir a BOP-2026-5415 - Aprobación definitiva presupuesto 2026."
             href="/tablon-de-anuncios/-/asset_publisher/x/content/id/32179816">
             BOP-2026-5415 - Aprobación definitiva presupuesto 2026.</a>
        </div></body></html>'''
        rows, next_page = parse_mirror_page(html)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BOP-2026-5415 - Aprobación definitiva presupuesto 2026.")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-18")
        self.assertTrue(rows[0]["adjuntos"][0]["url"].endswith("csv=BOP-2026-5415"))

    def test_archive_pagination_returns_next_page(self):
        html = '''<html><body>
          <a class="card-title" href="https://www.valdefuentes.es/tablon-de-anuncios/-/asset_publisher/x/content/id/77">Bando</a>
          <div class="lfr-pagination"><a href="/tablon-de-anuncios?p=2">Siguiente</a></div>
        </body></html>'''
        rows, next_page = parse_mirror_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_page, "https://www.valdefuentes.es/tablon-de-anuncios?p=2")

    def test_live_reader_follows_archive_pagination(self):
        first_url = MIRROR
        second_url = "https://www.valdefuentes.es/tablon-de-anuncios?p=2"
        first = '''<div class="card"><span>miércoles, 18 noviembre 2026</span>
          <a href="/tablon-de-anuncios/-/asset_publisher/x/content/id/77">Bases de empleo municipal</a></div>
          <div class="lfr-pagination"><a href="/tablon-de-anuncios?p=2">Siguiente</a></div>'''
        second = '''<div class="card"><span>martes, 17 noviembre 2026</span>
          <a href="/tablon-de-anuncios/-/asset_publisher/x/content/id/78">Aprobación presupuesto</a></div>
          <div class="lfr-pagination"><a href="javascript:;">Siguiente</a></div>'''
        session = _Session({first_url: first, second_url: second, "https://valdefuentes.sedelectronica.es/board/": "board"})
        adapter = ValdefuentesAyuntamientoAdapter("valdefuentes")
        adapter.session = session
        with patch("municipio.adapters.valdefuentes.read_board", return_value=BoardResult(
            "https://valdefuentes.sedelectronica.es/board/", [], 0, False
        )):
            result = adapter.read_anuncios("https://valdefuentes.sedelectronica.es/board/")
        self.assertEqual(session.visited, ["https://valdefuentes.sedelectronica.es/board/", first_url, second_url])
        self.assertEqual([r["id"] for r in result.anuncios], ["valdefuentes-mirror-77", "valdefuentes-mirror-78"])
        self.assertFalse(result.truncated)

    def test_official_planning_registry_rows(self):
        html = '''<table><tr><td>CC/026/2013</td><td>14/05/2013</td><td>PGM.M-001</td>
        <td>Valdefuentes</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=37060">ver</a></td></tr></table>'''
        rows = parse_sitex_registry(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "10198")
        self.assertEqual(rows[0]["titulo"], "PGM.M-001")


if __name__ == "__main__":
    unittest.main()
