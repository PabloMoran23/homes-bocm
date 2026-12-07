import unittest
from unittest.mock import patch

from municipio.adapters.hornachos import HornachosAyuntamientoAdapter, parse_listing


def _page(start, notices, next_offset=None):
    items = "".join(
        f'<li><a href="ver.php?pag={doc}" title="{title}. {date}"><span>{date}</span> . {title}</a></li>'
        for doc, date, title in notices
    )
    nav = f'<a href="/tablon.php?ini={next_offset}">2</a>' if next_offset is not None else ""
    return f'<html><body><h1>Tablón de Anuncios</h1>{items}{nav}</body></html>'


class HornachosTests(unittest.TestCase):
  def test_listing_pagination_keeps_non_urbanism_notices(self):
    first = _page(0, [("101", "05-02-2026", "Bases campamento de verano")], 10)
    second = _page(10, [("202", "04-02-2026", "Aprobación inicial del plan general")])
    rows1, next1 = parse_listing(first, "https://hornachos.es/tablon.php")
    rows2, _ = parse_listing(second, "https://hornachos.es/tablon.php?ini=10")
    self.assertEqual(len(rows1), len(rows2))
    self.assertEqual(rows1[0]["titulo"], "Bases campamento de verano")
    self.assertEqual(rows1[0]["fecha_publicacion"], "2026-02-05")
    self.assertEqual(next1, ["https://hornachos.es/tablon.php?ini=10"])
    self.assertNotEqual(rows1[0]["id"], rows2[0]["id"])


  def test_reader_visits_multiple_pages_and_retains_all_categories(self):
    pages = {
        "https://hornachos.es/tablon.php": _page(0, [("101", "05-02-2026", "Bases campamento de verano")], 10),
        "https://hornachos.es/tablon.php?ini=10": _page(10, [("202", "04-02-2026", "Aprobación inicial del plan general")]),
    }

    class Response:
        def __init__(self, url, text): self.url, self.text = url, text
        def raise_for_status(self): pass

    class Session:
        headers = {}
        def update(self, values): pass
        def get(self, url, timeout):
            if url in pages:
                return Response(url, pages[url])
            return Response(url, '<html><body>Notice details</body></html>')

    adapter = HornachosAyuntamientoAdapter("hornachos", {"request_delay_s": 0})
    with patch("municipio.adapters.hornachos.requests.Session", Session):
      result = adapter.read_anuncios("https://hornachos.es/tablon.php")
    self.assertEqual(len(result.anuncios), 2)
    self.assertGreaterEqual(result.clicks, 1)
    self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
