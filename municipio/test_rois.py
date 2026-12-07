import unittest
from unittest.mock import patch

from municipio.adapters.rois import BOARD, RoisAyuntamientoAdapter, parse_siotuga


def listing(page, entries):
    cards = "".join(
        f'<div class="noticia"><h3><a href="/sxc/gl/informacion/tablon/2026/{uid}.html">{category}</a></h3>'
        f'<p class="fecha">{day}/12/2026</p><p>{title}</p></div>'
        for uid, category, day, title in entries
    )
    pager = '<a href="?page=1">1</a><a href="?page=2">2</a>'
    return f'<html>{cards}{pager}</html>'


def detail(category, attachment=""):
    return f'''<html><div class="col-md-9"><div class="row"><div class="col-7 col-md-9">
      <h2>{category}</h2><p class="top40">Anuncio de proba {category}</p><p>EXP: 2026/E001/000001</p>
      {attachment}</div></div></div></html>'''


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.calls = []

    def post(self, url, data=None, **kwargs):
        self.calls.append(("POST", url, data))
        return FakeResponse("<html></html>")

    def get(self, url, **kwargs):
        self.calls.append(("GET", url, None))
        if "page=2" in url:
            return FakeResponse(listing(2, [("ANUNCIO_PROG_20261202090000002", "Emprego", "02", "Resolución de contratación")]))
        if "page=1" in url:
            return FakeResponse(listing(1, [("ANUNCIO_PROG_20261201090000001", "Urbanismo", "01", "Aprobación inicial PXOM")]))
        if "ANUNCIO_PROG_20261201090000001" in url:
            return FakeResponse(detail("Urbanismo", '<a href="/sxc/export/sites/rois/recursos/downloads/Tablon/2026/file.pdf">Bases</a>'))
        if "ANUNCIO_PROG_20261202090000002" in url:
            return FakeResponse(detail("Emprego"))
        raise AssertionError(url)


class RoisAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_preserves_non_urbanism_notice(self):
        session = FakeSession()
        adapter = RoisAyuntamientoAdapter("rois", {"request_delay_s": 0})
        with patch("municipio.adapters.rois.requests.Session", return_value=session):
            result = adapter.read_anuncios(BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 8)  # both mirrors: archive searches/pages, then two deduplicated details
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertIn("Resolución de contratación", by_title)
        self.assertEqual(by_title["Resolución de contratación"]["categoria"], "Emprego")
        urban = by_title["Aprobación inicial PXOM"]
        self.assertEqual(urban["fecha_publicacion"], "2026-12-01")
        self.assertEqual(urban["expediente"], "2026/E001/000001")
        self.assertEqual(urban["descripcion"], "Anuncio de proba Urbanismo")
        self.assertEqual(urban["adjuntos"][0]["url"], "https://sede.rois.gal/sxc/export/sites/rois/recursos/downloads/Tablon/2026/file.pdf")

    def test_parses_verified_siotuga_plan_row(self):
        html = '''<table id="inventoryTableSortable"><tbody><tr>
          <td>15074</td><td>Rois</td><td>Plan xeral de ordenación municipal</td><td>2002-01-21</td>
          <td>Planeamento xeral non adaptado á LOUG</td><td><a href="inventario.php?inv=1&amp;idconcello=15074">Inventario</a></td>
          </tr></tbody></table>'''
        row = parse_siotuga(html)[0]
        self.assertEqual(row["fecha_aprob"], "2002-01-21")
        self.assertEqual(row["codigo_ine"], "15074")
        self.assertIsNone(row["geometry"])


if __name__ == "__main__":
    unittest.main()
