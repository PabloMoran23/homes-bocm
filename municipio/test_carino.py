import unittest
from datetime import date
from urllib.parse import urlparse
from urllib.request import Request

from municipio.adapters.carino import BOARD_URL, _read_listing_range


def listing(path, category, published, title, pagination=""):
    return f'''<html><form id="formBuscadorNoticias"></form>
      <div class="noticia"><h3><a href="{path}">{category}</a></h3>
      <p class="fecha">{published}</p><p>{title}</p></div>
      <div id="pagination">{pagination}</div></html>'''


class CarinoAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        html = listing("/sxc/es/informacion/tablon/2026/notice.html", "RECAUDACION",
                       "06/10/2021", "PADRÓN PUESTOS DE MERCADO")
        rows, pages, truncated = _read_listing_range(
            BOARD_URL, date(2021, 1, 1), date(2021, 12, 31), lambda request: html
        )
        self.assertEqual(pages, 1)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "RECAUDACION")
        self.assertEqual(rows[0]["titulo"], "PADRÓN PUESTOS DE MERCADO")
        self.assertEqual(rows[0]["fecha_publicacion"], "2021-10-06")
        self.assertEqual(urlparse(rows[0]["url"]).scheme, "https")

    def test_follows_all_exposed_listing_pages(self):
        second_url = BOARD_URL + "?page=2"
        first = listing("/sxc/es/informacion/tablon/2026/one.html", "SECRETARIA",
                        "01/02/2026", "CALENDARIO LABORAL",
                        f'<a rel="next" href="{second_url}">Siguiente</a>')
        second = listing("/sxc/es/informacion/tablon/2026/two.html", "CONTRATACION",
                         "02/02/2026", "SUMINISTRO DE MATERIAL")
        seen = []

        def fake_fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        rows, pages, truncated = _read_listing_range(
            BOARD_URL, date(2026, 1, 1), date(2026, 12, 31), fake_fetch
        )
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[1]["titulo"], "SUMINISTRO DE MATERIAL")
        self.assertEqual(seen, [BOARD_URL, second_url])


if __name__ == "__main__":
    unittest.main()
