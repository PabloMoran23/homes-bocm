import unittest

from municipio.adapters.godella import GodellaAyuntamientoAdapter, parse_notice_page, parse_rss


def listing(ids, start):
    options = '<option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option>'
    rows = "".join(
        f'<tr><td><a href="anuncio.aspx?id={number}">ver</a></td>'
        f'<td><span>01/12/2026 - 31/12/2026</span></td><td>{title}</td></tr>'
        for number, title in ids
    )
    return f'''<form id="aspnetForm"><input name="__VIEWSTATE" value="{start}" />
    <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>
    <table>{rows}</table></form>'''


class Response:
    def __init__(self, text, url="https://sede.godella.es/tablondeanuncios/default.aspx"):
        self.text, self.url = text, url
        self.content = text.encode()

    def raise_for_status(self):
        return None


class Session:
    def __init__(self):
        self.headers = {}
        self.posts = 0

    def get(self, url, **kwargs):
        if "default.aspx" in url:
            return Response(listing([(12, "Convocatoria de empleo público")], "first"), url)
        if "tablon_rss" in url:
            return Response('<rss><channel><item><title>Convocatoria de empleo público</title>'
                            '<link>https://sede.godella.es/tablondeanuncios/anuncio.aspx?id=12</link>'
                            '<pubDate>Tue, 01 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>', url)
        if "transparencia/tablon-edictos" in url:
            return Response("<html><body>archivo antiguo</body></html>", url)
        if "anuncio.aspx?id=" in url:
            return Response("<html><h1>Convocatoria de empleo público</h1>Expuesto actualmente desde el día "
                            "01/12/2026 <a href='documento.aspx?id=30'>Bases</a></html>", url)
        raise AssertionError(url)

    def post(self, url, data, **kwargs):
        self.posts += 1
        return Response(listing([(11, "Aprobación de ordenanza municipal")], "second"), url)


class GodellaAdapterTests(unittest.TestCase):
    def test_list_parser_preserves_non_urbanism_and_published_dates(self):
        page = listing([(42, "Convocatoria de empleo público")], "view")
        rows, pages, _fields = parse_notice_page(page)
        self.assertEqual(len(pages), 2)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")
        self.assertEqual(rows[0]["url"], "https://sede.godella.es/tablondeanuncios/anuncio.aspx?id=42")

    def test_rss_records_are_parsed_with_iso_dates(self):
        rows = parse_rss('<rss><channel><item><title>Edicto municipal</title>'
                         '<link>https://sede.godella.es/tablondeanuncios/anuncio.aspx?id=8</link>'
                         '<pubDate>Tue, 01 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>')
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")
        self.assertEqual(rows[0]["id"], "godella-sedipualba-8")

    def test_reader_visits_multiple_pages_and_deduplicates_rss(self):
        adapter = GodellaAyuntamientoAdapter("godella")
        fake = Session()
        original = __import__("municipio.adapters.godella", fromlist=["requests"]).requests.Session
        try:
            __import__("municipio.adapters.godella", fromlist=["requests"]).requests.Session = lambda: fake
            result = adapter.read_anuncios("https://sede.godella.es/tablondeanuncios/default.aspx")
        finally:
            __import__("municipio.adapters.godella", fromlist=["requests"]).requests.Session = original
        self.assertEqual(fake.posts, 1)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["adjuntos"][0]["titulo"], "Bases")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
