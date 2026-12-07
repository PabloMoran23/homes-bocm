import unittest
from urllib.parse import urlparse

from municipio.adapters.negreira import BOARD_URL, NegreiraAyuntamientoAdapter


def listing(category, published, title, detail, pages=""):
    return f'''<html><div class="noticia"><h3><a href="{detail}">{category}</a></h3>
    <p class="fecha">{published}</p><p>{title}</p></div><div id="pagination">{pages}</div></html>'''


def detail(category, published, title, expediente=""):
    return f'''<html><div class="col-7"><h2>{category}</h2><div>{published}</div></div>
    <p>{title}</p><div class="article"><contenidoCooficial><p>EXP: {expediente}</p></contenidoCooficial>
    <div class="listado-pag"><a title="Documento oficial" href="/sxc/export/sites/negreira/recursos/downloads/Tablon/documento.pdf">PDF (20 kb)</a></div></div></html>'''


class FakeResponse:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self, pages, details):
        self.pages = pages
        self.details = details
        self.headers = {}
        self.visited = []

    def get(self, url, timeout):
        self.visited.append(url)
        content = self.pages.get(url, self.details.get(url))
        if content is None:
            raise AssertionError(f"unexpected URL: {url}")
        return FakeResponse(url, content)


class NegreiraNoticeBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_non_urbanism_notice_with_metadata(self):
        page2 = BOARD_URL + "?page=2"
        detail1 = "https://sede.concellodenegreira.es/sxc/gl/informacion/tablon/2026/ANUNCIO_1.html"
        detail2 = "https://sede.concellodenegreira.es/sxc/gl/informacion/tablon/2026/ANUNCIO_2.html"
        first = listing("emprego", "02/12/2026", "Listaxe admitidas definitivos BOLSA SAF", "/sxc/gl/informacion/tablon/2026/ANUNCIO_1.html",
                        f'<a href="{page2}">2</a>')
        second = listing("Secretaría", "22/10/2026", "Eleccións a Cortes Xerais", "/sxc/gl/informacion/tablon/2026/ANUNCIO_2.html")
        adapter = NegreiraAyuntamientoAdapter("negreira")
        adapter.session = FakeSession(
            {BOARD_URL: first, page2: second},
            {detail1: detail("emprego", "02/12/2026", "Listaxe admitidas definitivos BOLSA SAF", "2026/A001/1"),
             detail2: detail("Secretaría", "22/10/2026", "Eleccións a Cortes Xerais", "2026/G001/2")},
        )
        result = adapter.read_anuncios(BOARD_URL)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        by_category = {row["categoria"]: row for row in result.anuncios}
        employment = by_category["emprego"]
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["expediente"], "2026/A001/1")
        self.assertTrue(employment["adjuntos"][0]["url"].startswith("https://"))
        self.assertEqual(by_category["Secretaría"]["titulo"], "Eleccións a Cortes Xerais")
        self.assertEqual(len(adapter.session.visited), 4)

    def test_parser_discovers_archived_pagination_link(self):
        html = listing("ALCALDÍA", "17/06/2026", "BANDO LIMPIEZA", "/sxc/gl/informacion/tablon/2026/ANUNCIO_3.html",
                       '<a href="/sxc/gl/informacion/tablon/index.html?page=2">2</a>')
        rows, links = NegreiraAyuntamientoAdapter.parse_page(html)
        self.assertEqual(rows[0]["titulo"], "BANDO LIMPIEZA")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-17")
        self.assertEqual(links, [BOARD_URL + "?page=2"])
        self.assertEqual(urlparse(rows[0]["url"]).scheme, "https")


if __name__ == "__main__":
    unittest.main()
