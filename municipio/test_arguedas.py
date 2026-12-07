import unittest

from municipio.adapters.arguedas import (
    ARCHIVE_URL,
    CURRENT_URL,
    ArguedasAyuntamientoAdapter,
    parse_listing,
)


def listing(notices, pages=1):
    options = "".join(
        f'<option value="{page - 1}">Página {page} de {pages}</option>'
        for page in range(1, pages + 1)
    )
    pager = f'<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>' if pages > 1 else ""
    rows = "".join(
        f'<tr><td><a href="anuncio.aspx?id={key}"></a></td>'
        f'<td>{start} - {end}</td><td>{title}</td></tr>'
        for key, start, end, title in notices
    )
    return f'<form><input type="hidden" name="__VIEWSTATE" value="state"></form>{pager}<table class="gridview"><tr><th></th><th>Fecha</th><th>Anuncio</th></tr>{rows}</table>'


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posts = []

    def get(self, url, timeout):
        if url == CURRENT_URL:
            return FakeResponse(listing([("3", "03/03/2026", "10/03/2026", "CIERRE OFICINAS MUNICIPALES")]))
        if url == ARCHIVE_URL:
            return FakeResponse(listing([("1", "01/01/2026", "08/01/2026", "APROBACIÓN DE ORDENANZA")], pages=2))
        if url.endswith("tablon_rss.aspx"):
            return FakeResponse('<rss><channel><item><title>CIERRE OFICINAS MUNICIPALES</title><link>https://sedeelectronica.arguedas.es/tablondeanuncios/anuncio.aspx?id=3</link><pubDate>Tue, 03 Mar 2026 00:00:00 GMT</pubDate></item></channel></rss>')
        if "id=1" in url or "id=2" in url or "id=3" in url:
            return FakeResponse("<html><body>Código de anuncio: " + url.rsplit("=", 1)[-1] + "</body></html>")
        raise AssertionError(f"Unexpected GET: {url}")

    def post(self, url, data, timeout):
        self.posts.append((url, data))
        return FakeResponse(listing([("2", "02/02/2026", "09/02/2026", "ANUNCIO DE EMPLEO")]))


class TestArguedasAdapter(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = listing([("17", "04/05/2026", "19/05/2026", "CIERRE OFICINAS MUNICIPALES")])
        rows, pages = parse_listing(html)
        self.assertEqual(pages, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CIERRE OFICINAS MUNICIPALES")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-05-19")

    def test_confirmed_empty_year_archive_is_complete(self):
        rows, pages = parse_listing("<html><body>No se han encontrado anuncios</body></html>", ARCHIVE_URL)
        self.assertEqual(rows, [])
        self.assertEqual(pages, 1)

    def test_reads_every_archive_page_and_unions_current_list(self):
        adapter = ArguedasAyuntamientoAdapter("arguedas")
        session = FakeSession()
        adapter._new_session = lambda: session
        result = adapter.read_anuncios("https://sedeelectronica.arguedas.es/tablondeanuncios/default.aspx")
        self.assertFalse(result.truncated)
        self.assertEqual({row["fuente_id"] for row in result.anuncios}, {"1", "2", "3"})
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(session.posts), 1)
        self.assertEqual(session.posts[0][1]["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], "1")
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"APROBACIÓN DE ORDENANZA", "ANUNCIO DE EMPLEO", "CIERRE OFICINAS MUNICIPALES"},
        )


if __name__ == "__main__":
    unittest.main()
