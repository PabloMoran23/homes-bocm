import unittest
from unittest.mock import patch

from municipio.adapters.elche_de_la_sierra import ElcheDeLaSierraAdapter, parse_listing


class ElcheBoardTests(unittest.TestCase):
  def test_non_urbanism_notice_is_kept(self):
    html = '''<table><tr><td>04/11/2026 - 03/12/2026</td><td><a href="anuncio.aspx?id=1">Elección juez de paz</a></td></tr></table>'''
    rows = parse_listing(html, "https://elchedelasierra.sedipualba.es/tablondeanuncios/default.aspx")
    self.assertEqual(rows[0]["titulo"], "Elección juez de paz")
    self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-04")
    self.assertEqual(rows[0]["fecha_fin"], "2026-12-03")

  def test_reads_next_archive_page(self):
    first = '''<table><tr><td>01/01/2026 - 31/01/2026</td><td><a href="anuncio.aspx?id=11">No urbanístico</a></td></tr></table><a href="?page=2">Siguiente</a>'''
    second = '''<table><tr><td>02/01/2026 - 01/02/2026</td><td><a href="anuncio.aspx?id=12">Otro aviso</a></td></tr></table>'''
    detail = "<html><body>Detalle</body></html>"

    class Response:
        def __init__(self, url, text): self.url, self.text = url, text
        def raise_for_status(self): pass

    class Session:
        def __init__(self): self.headers = {}; self.calls = []
        def get(self, url, timeout):
            self.calls.append(url)
            if "tablon_rss.aspx" in url:
                return Response(url, "<rss><channel><item><title>Aviso</title><link>https://elchedelasierra.sedipualba.es/tablondeanuncios/anuncio.aspx?id=11</link></item></channel></rss>")
            if "page=2" in url: return Response(url, second)
            if "anuncio.aspx" in url: return Response(url, detail)
            return Response(url, first)

    session = Session()
    import municipio.adapters.elche_de_la_sierra as adapter
    with patch.object(adapter.requests, "Session", return_value=session):
      result = ElcheDeLaSierraAdapter("elche-de-la-sierra").read_anuncios(
          "https://elchedelasierra.sedipualba.es/tablondeanuncios/default.aspx")
    self.assertEqual({r["documento_id"] for r in result.anuncios}, {"11", "12"})
    self.assertIn("?page=2", session.calls[1])
    self.assertFalse(result.truncated)


if __name__ == "__main__":
  unittest.main()
