import unittest

from municipio.adapters.atzeneta_d_albaida import (
    AtzenetaDAlbaidaAdapter,
    BOARD_URL,
    PAGE_SELECTOR,
    parse_detail,
    parse_listing,
)


def listing(ids, pages=()):
    rows = "".join(
        f'<tr><td><a href="anuncio.aspx?id={notice_id}">ver</a></td>'
        f'<td><span id="date_{notice_id}">05/06/2026 - 30/06/2026</span></td>'
        f'<td>Public notice {notice_id}</td></tr>'
        for notice_id in ids
    )
    options = "".join(f'<option value="{page}">Page {page}</option>' for page in pages)
    return (
        '<form><input type="hidden" name="__VIEWSTATE" value="state">'
        f'<select name="{PAGE_SELECTOR}">{options}</select></form>'
        f'<table class="gridview"><tr><th>Date</th></tr>{rows}</table>'
    )


def detail(notice_id):
    return f'''<div id="contenido"><div id="leer">
      <div class="fechas-exposicion">Expuesto actualmente desde el día 05/06/2026</div>
      <h2>Public notice {notice_id}</h2><span id="seal">Código de anuncio: {notice_id}</span>
      <div style="background-color:#fff"><p>Expediente: EXP-{notice_id}</p><p>Open notice details.</p></div>
      <div class="adjunto"><div class="adjunto-titulo">Notice PDF</div>
      <a href="documento.aspx?id={notice_id + 1000}&amp;modo=guardar">Download</a></div>
    </div></div>'''


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.posts = []

    def get(self, url, **kwargs):
        if "tablon_rss.aspx" in url:
            return FakeResponse("<rss><channel></channel></rss>")
        if "pub=false" in url:
            return FakeResponse(listing([2], pages=["1"]))
        if "anuncio.aspx?id=" in url:
            return FakeResponse(detail(int(url.rsplit("=", 1)[-1])))
        return FakeResponse(listing([1]))

    def post(self, url, data, **kwargs):
        self.posts.append((url, data))
        return FakeResponse(listing([3]))


class AtzenetaParserTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notice_and_explicit_dates(self):
        rows, pages = parse_listing(listing([11], pages=["1", "2"]))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-46003-11")
        self.assertEqual(rows[0]["titulo"], "Public notice 11")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-05")
        self.assertEqual(rows[0]["fecha_fin"], "2026-06-30")
        self.assertEqual(pages, ["1", "2"])

    def test_detail_preserves_description_and_attachment(self):
        rows, _ = parse_listing(listing([12]))
        parsed = parse_detail(detail(12), rows[0], rows[0]["url"])
        self.assertEqual(parsed["expediente"], "EXP-12")
        self.assertIn("Open notice details", parsed["descripcion"])
        self.assertEqual(parsed["adjuntos"][0]["titulo"], "Notice PDF")
        self.assertEqual(
            parsed["adjuntos"][0]["url"],
            "https://atzenetadalbaida.sede.dival.es/tablondeanuncios/documento.aspx?id=1012&modo=guardar",
        )

    def test_reader_visits_and_unions_paginated_archive(self):
        adapter = AtzenetaDAlbaidaAdapter("atzeneta-d-albaida")
        fake_session = FakeSession()
        adapter._session_factory = lambda: fake_session
        result = adapter.read_anuncios(BOARD_URL)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2", "3"})
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(fake_session.posts[0][1][PAGE_SELECTOR], "1")


if __name__ == "__main__":
    unittest.main()
