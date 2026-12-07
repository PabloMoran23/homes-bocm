import unittest
from urllib.parse import urlparse

from municipio.adapters.belver_de_cinca import (
    ACTIVE_BOARD,
    ARCHIVE_BOARD,
    PAGE_FIELD,
    YEAR_FIELD,
    BelverDeCincaAyuntamientoAdapter,
    parse_listing,
    parse_municipal_web_listing,
)


def listing(ids, page_options=""):
    rows = "".join(
        f'<tr><td><a href="{ACTIVE_BOARD}anuncio.aspx?id={notice_id}">ver</a></td>'
        f'<td><span>01/02/2025 - 10/02/2025</span></td><td>{title}</td></tr>'
        for notice_id, title in ids
    )
    return (
        '<form action="./default.aspx?pub=false" method="post">'
        '<input type="hidden" name="__VIEWSTATE" value="state" />'
        '<input type="hidden" name="__EVENTVALIDATION" value="validation" />'
        f'<select name="{YEAR_FIELD}"><option value="2025" selected="selected">2025</option></select>'
        f'<select name="{PAGE_FIELD}">{page_options}</select></form>'
        f'<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>{rows}</table>'
    )


def detail(title, notice_id):
    return (
        f'<div id="contenido"><div class="fechas-exposicion">Expuesto actualmente desde el día 01/02/2025</div>'
        f'<h2>{title}</h2><span id="ctl00_ctl00_cphM_cph_lblCodigo">Código de anuncio: {notice_id}</span>'
        '<a href="documento.aspx?id=444&modo=guardar" title="Anexo">Anexo</a></div>'
    )


class FakeResponse:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posts = []
        self.active = listing([(10, "Bases de ordenanza fiscal")])
        self.page1 = listing(
            [(11, "Convocatoria de empleo público")],
            '<option value="0" selected="selected">Página 1 de 2</option><option value="1">Página 2 de 2</option>',
        )
        self.page2 = listing(
            [(12, "Anuncio de aprobación del presupuesto municipal")],
            '<option value="0">Página 1 de 2</option><option value="1" selected="selected">Página 2 de 2</option>',
        )

    def get(self, url, timeout=0):
        parsed = urlparse(url)
        if "pub=false" in url:
            return FakeResponse(
                '<form><input name="__VIEWSTATE" value="state" />'
                f'<select name="{YEAR_FIELD}"><option value="2025">2025</option></select></form>'
            )
        if "anuncio.aspx?id=" in url:
            notice_id = parsed.query.split("id=")[1]
            title = {"10": "Bases de ordenanza fiscal", "11": "Convocatoria de empleo público", "12": "Anuncio de aprobación del presupuesto municipal"}[notice_id]
            return FakeResponse(detail(title, notice_id))
        return FakeResponse(self.active)

    def post(self, url, data, timeout=0):
        self.posts.append((data.get("__EVENTTARGET"), data.get(data.get("__EVENTTARGET"))))
        if data.get("__EVENTTARGET") == YEAR_FIELD:
            return FakeResponse(self.page1)
        if data.get("__EVENTTARGET") == PAGE_FIELD:
            return FakeResponse(self.page2)
        raise AssertionError("unexpected form post")


class BelverDeCincaAdapterTests(unittest.TestCase):
    def test_listing_parser_keeps_non_urbanism_notice_and_explicit_dates(self):
        html = listing([(23, "Convocatoria de empleo público")])
        row = parse_listing(html, ARCHIVE_BOARD)[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo público")
        self.assertEqual(row["fecha_publicacion"], "2025-02-01")
        self.assertEqual(row["fecha_fin"], "2025-02-10")
        self.assertEqual(row["url"], ACTIVE_BOARD + "anuncio.aspx?id=23")

    def test_municipal_website_archive_keeps_original_category_and_date(self):
        html = '''<div class="portlet-asset-publisher"><div class="card-body">
          <span class="date">miércoles, 9 febrero 2022</span>
          <a class="card-title" href="https://www.belverdecinca.es/tabl%C3%B3n-de-anuncios/-/asset_publisher/x/content/id/123">Aviso municipal</a>
          <span class="category">Última hora</span><p class="card-text">Aviso público</p>
        </div></div>'''
        row = parse_municipal_web_listing(html)[0]
        self.assertEqual(row["id"], "belver-web-board-123")
        self.assertEqual(row["fecha_publicacion"], "2022-02-09")
        self.assertEqual(row["categoria"], "Última hora")
        self.assertEqual(row["descripcion"], "Aviso público")

    def test_read_anuncios_follows_all_archive_pages_and_unions_active(self):
        session = FakeSession()
        adapter = BelverDeCincaAyuntamientoAdapter("belver-de-cinca")
        # Inject a deterministic public read session while exercising the same
        # page discovery, archive traversal, detail parsing and de-duplication.
        import municipio.adapters.belver_de_cinca as module
        original = module.requests.Session
        module.requests.Session = lambda: session
        try:
            result = adapter.read_anuncios(ACTIVE_BOARD)
        finally:
            module.requests.Session = original
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"10", "11", "12"})
        self.assertIn("Convocatoria de empleo público", {row["titulo"] for row in result.anuncios})
        self.assertEqual(len(session.posts), 2)
        self.assertTrue(any("documento.aspx?id=444" in a["url"] for row in result.anuncios for a in row["adjuntos"]))


if __name__ == "__main__":
    unittest.main()
