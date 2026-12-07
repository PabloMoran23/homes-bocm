import unittest

from municipio.adapters.quiros import (
    CURRENT_BOARD, LEGACY_BOARD, QuirosAyuntamientoAdapter,
    _current_listing_pages, _next_page, _parse_current_list, _parse_legacy_list,
)


class QuirosNoticeParserTests(unittest.TestCase):
    def test_current_list_keeps_non_urbanism_notice_and_date(self):
        page = '''<table class="gridview"><tr
          class="clickable"><td><a href="/tablondeanuncios/anuncio.aspx?id=75" title="Haga clic aquí para ver el anuncio">
          <img alt="Bando corte de carretera"/></a></td><td><span>06/12/2026 - 20/12/2026</span></td><td>Bando corte de carretera</td>
          </tr></table>'''
        rows = _parse_current_list(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando corte de carretera")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-20")
        self.assertEqual(rows[0]["url"], "https://quiros.sedelectronica.e-ayuntamiento.es/tablondeanuncios/anuncio.aspx?id=75")

    def test_legacy_parser_collects_multiple_publication_pages(self):
        first = '''<table summary="Tabla con la Lista de Publicaciones para el Grupo 01.- Nuestro Ayuntamiento.">
        <tr><td>Pleno ordinario</td><td>17/09/2025</td><td>22/09/2025</td><td><a href="/informacionpublica/infopublica_ver.action?id=12" title="Mostrar Pleno ordinario">Mostrar</a></td></tr>
        </table><a rel="next" href="?page=2">Siguiente</a>'''
        second = '''<table summary="Tabla con la Lista de Publicaciones para el Grupo 01.- Nuestro Ayuntamiento.">
        <tr><td>Reparación fuente municipal</td><td>10/09/2025</td><td></td><td><a href="/informacionpublica/infopublica_ver.action?id=13" title="Mostrar Reparación fuente municipal">Mostrar</a></td></tr>
        </table>'''
        page_one = _parse_legacy_list(first, LEGACY_BOARD)
        page_two = _parse_legacy_list(second, LEGACY_BOARD)
        self.assertEqual(_next_page(__import__("bs4").BeautifulSoup(first, "html.parser"), LEGACY_BOARD),
                         LEGACY_BOARD.split("?", 1)[0] + "?page=2")
        self.assertEqual([r["documento_id"] for r in page_one + page_two], ["12", "13"])
        self.assertEqual(page_one[0]["fecha_publicacion"], "2025-09-17")
        self.assertEqual(page_two[0]["titulo"], "Reparación fuente municipal")

    def test_current_board_posts_through_all_pager_pages(self):
        def page(notice_id, option):
            return f'''<form><input type="hidden" name="__VIEWSTATE" value="state-{option}"/>
            <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">
            <option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option></select>
            <table class="gridview"><tr><td><a href="/tablondeanuncios/anuncio.aspx?id={notice_id}"
            title="Haga clic aquí para ver el anuncio"><img alt="Notice {notice_id}"/></a></td>
            <td>01/01/2026 - 31/01/2026</td></tr></table></form>'''

        class FakeResponse:
            def __init__(self, text):
                self.text = text

            def raise_for_status(self):
                return None

        class FakeSession:
            def __init__(self):
                self.posts = []

            def post(self, url, data, timeout):
                self.posts.append(data)
                return FakeResponse(page("101" if len(self.posts) == 1 else "102", len(self.posts)))

        session = FakeSession()
        pages, clicks = _current_listing_pages(session, CURRENT_BOARD, page("100", 0))
        records = [row for html in pages for row in _parse_current_list(html)]
        self.assertEqual(clicks, 2)
        self.assertEqual([row["documento_id"] for row in records], ["101", "102"])
        self.assertEqual(session.posts[0]["ctl00$ctl00$cphM$cph$ddlArea"], "61")

    def test_adapter_declares_normal_projects_and_licences_methods(self):
        adapter = QuirosAyuntamientoAdapter("quiros")
        self.assertTrue(callable(adapter.backfill_proyectos))
        self.assertTrue(callable(adapter.backfill_licencias))


if __name__ == "__main__":
    unittest.main()
