import unittest
from unittest.mock import patch

from municipio.adapters.carrion_de_los_cespedes import (
    BOARD, CarrionDeLosCespedesAdapter, parse_page,
)


def page(reference, title, next_href=""):
    next_link = f'<a rel="next" href="{next_href}">Siguiente</a>' if next_href else ""
    cells = ["41025", str(reference), "ALCALDÍA", f"/tablon-1.0/servlet/obtenerAnuncio?idAnuncio={reference}", "",
             title, "ALCALDÍA", "16/06/2026 11:00:00", "C", "", "31/12/2026"]
    return ('<table class="tablaGrid"><tr class="odd">' + ''.join(f'<td>{x}</td>' for x in cells) +
            '</tr></table>' + next_link)


class CarrionBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        rows, next_url = parse_page(page(297, "Fiestas Locales 2027"))
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Fiestas Locales 2027")
        self.assertEqual(row["categoria"], "ALCALDÍA")
        self.assertEqual(row["fecha_publicacion"], "2026-06-16")
        self.assertEqual(row["fecha_fin"], "2026-12-31")
        self.assertTrue(row["url"].startswith("https://sede.carriondeloscespedes.es/"))

    def test_reader_follows_multiple_pages_and_deduplicates(self):
        class Response:
            def __init__(self, text, url):
                self.text, self.url = text, url
                self.apparent_encoding = "utf-8"
            def raise_for_status(self):
                pass

        class Session:
            headers = {}
            def __init__(self):
                self.calls = []
            def get(self, url, timeout):
                self.calls.append(url)
                if len(self.calls) == 1:
                    return Response(page(1, "Bolsa de empleo", "/tablon/page/2"), url)
                return Response(page(2, "Fiestas Locales 2027"), url)

        session = Session()
        with patch("municipio.adapters.carrion_de_los_cespedes.requests.Session", return_value=session):
            result = CarrionDeLosCespedesAdapter().read_anuncios(BOARD)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["referencia"] for r in result.anuncios], ["1", "2"])
        self.assertEqual(len(session.calls), 2)


if __name__ == "__main__":
    unittest.main()
