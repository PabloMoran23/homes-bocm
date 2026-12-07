from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.coripe import BOARD_URL, CoripeAyuntamientoAdapter, _parse_listing


def listing(ref: str, category: str, title: str, date: str, next_page: str = "") -> str:
    pager = f'<a href="{next_page}">&gt;</a>' if next_page else ""
    return f'''<html><div class="displaytag"><table id="row"><tbody><tr>
      <td>41035</td><td>{ref}</td><td>{category}</td>
      <td>/tablon-1.0/servlet/obtenerAnuncio?idAnuncio={ref}</td><td></td>
      <td>{title}</td><td>ALCALDIA</td><td>{date}</td><td>C</td>
      <td>permanent-{ref}</td><td>31/12/2030</td><td></td><td></td>
      </tr></tbody></table>{pager}</div>
      <div>Registros: 2, mostrando todos</div></html>'''


class CoripeBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_category_and_explicit_dates(self):
        page = listing("7", "Empleo", "Bolsa de empleo", "10/04/2026 13:09:00")
        rows, next_urls, total, _ = _parse_listing(page, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["titulo"], "Bolsa de empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-10")
        self.assertEqual(rows[0]["fecha_fin"], "2030-12-31")
        self.assertFalse(next_urls)
        self.assertEqual(total, 2)

    def test_read_anuncios_follows_all_listing_pages(self):
        pages = {
            BOARD_URL: listing("7", "Empleo", "Bolsa de empleo", "10/04/2026 13:09:00", "/tablon-1.0/do/listado?page=2"),
            "https://sede.coripe.es/tablon-1.0/do/listado?page=2": listing("8", "Bandos", "Aviso municipal", "11/04/2026 09:00:00"),
        }

        class FakeResponse:
            def __init__(self, url):
                self.url, self.text = url, pages[url]
            def raise_for_status(self):
                pass

        class FakeSession:
            headers = {}
            def get(self, url, timeout):
                return FakeResponse(url)

        with patch("municipio.adapters.coripe.requests.Session", return_value=FakeSession()):
            result = CoripeAyuntamientoAdapter("coripe").read_anuncios(BOARD_URL)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["referencia"] for row in result.anuncios}, {"7", "8"})


if __name__ == "__main__":
    unittest.main()
