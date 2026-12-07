import unittest

from municipio.adapters.pinar import (
    ARCHIVE_URL,
    BOARD_URL,
    PinarAyuntamientoAdapter,
    _next_moad_page,
    parse_archive_page,
    parse_moad_page,
)


def moad_row(number: str, title: str, published: str) -> str:
    return f"""<tr class="rich-table-row"><td><a>N.º {number}</a>
      <b><a>{title}</a></b><span>Publicado el {published} 10:00:00</span>
      <span>Fecha fin el 31/12/2026 23:59:59</span></td></tr>"""


class Response:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posted = 0

    def get(self, url, **kwargs):
        if "codOrganismo=TA159" in url or "bandejaAnuncios.htm" in url:
            html = '<div id="idBandejaAnuncios">' + moad_row("2026/0000000002", "Aviso vecinal", "02/12/2026")
            html += '<div class="rich-datascr"><span class="rich-datascr-act">1</span><a data-page="2">2</a></div></div>'
            return Response("https://moad.dipgra.es/moad/Gtablon_web-moad/bandejaAnuncios.htm", html)
        if url == ARCHIVE_URL:
            html = '''<html><div class="noticia"><a href="/participacion/anuncios/aviso/">Ir al detalle</a>
                <time>03 junio 2024</time><h3>Aviso de corte de agua</h3></div></html>'''
            return Response(url, html)
        if url.endswith("/aviso/"):
            return Response(url, "<main><h1>Aviso de corte de agua</h1><p>lunes 03 de junio 2024</p></main>")
        raise AssertionError(f"Unexpected GET: {url}")

    def post(self, url, **kwargs):
        self.posted += 1
        html = '<div id="idBandejaAnuncios">' + moad_row("2026/0000000001", "Ordenanza de caminos", "01/12/2026") + '</div>'
        return Response(url, html)


class PinarAdapterTests(unittest.TestCase):
    def test_moad_parser_keeps_non_urbanism_notice_and_original_dates(self):
        page = '<div id="idBandejaAnuncios">' + moad_row("2026/0000000002", "Aviso vecinal", "02/12/2026") + '</div>'
        rows = parse_moad_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso vecinal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["documento_id"], "2026/0000000002")

    def test_moad_pagination_follows_next_rendered_page(self):
        first = '''<form id="idBandejaAnuncios"><div class="rich-datascr">
          <span class="rich-datascr-act">1</span><a data-page="2">2</a>
          </div><input name="javax.faces.ViewState" value="view-1"></form>'''
        request = _next_moad_page(first)
        self.assertEqual(request["idBandejaAnuncios:j_id104:ds"], "2")
        self.assertEqual(request["javax.faces.ViewState"], "view-1")

    def test_read_unions_board_pages_and_municipal_archive(self):
        adapter = PinarAyuntamientoAdapter("pinar", base_url="https://pinar.es")
        adapter.session = FakeSession()
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual(adapter.session.posted, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Aviso vecinal", titles)
        self.assertIn("Ordenanza de caminos", titles)
        self.assertIn("Aviso de corte de agua", titles)

    def test_archive_parser_follows_archive_page_and_keeps_employment_notice(self):
        html = '''<div class="noticia"><a href="/participacion/anuncios/empleo/">Ir al detalle</a>
          <time>01 julio 2024</time><h3>Acta de examen de auxiliar</h3></div>
          <a rel="next" href="?page=2">Siguiente</a>'''
        rows, next_page = parse_archive_page(html, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Acta de examen de auxiliar")
        self.assertTrue(next_page.endswith("?page=2"))


if __name__ == "__main__":
    unittest.main()
