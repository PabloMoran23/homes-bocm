import unittest
from urllib.parse import urlparse, parse_qs

from municipio.adapters.sabinanigo import (
    ARCHIVE,
    PAGE_SELECT,
    SabinanigoAyuntamientoAdapter,
    _read_archive,
    _read_year_archives,
    parse_archive_page,
    parse_detail,
    parse_notice_rows,
    parse_normative_documents,
)


def archive_html(page: int, notices: list[tuple[int, str]]) -> str:
    options = "".join(
        f'<option value="{idx}"{" selected=\"selected\"" if idx == page else ""}>Página {idx + 1} de 2</option>'
        for idx in range(2)
    )
    rows = "".join(
        f'<tr><td>12/03/2026 - 20/03/2026</td><td><a href="anuncio.aspx?id={key}">{title}</a></td></tr>'
        for key, title in notices
    )
    return f'<form id="aspnetForm"><input type="hidden" name="__VIEWSTATE" value="state-{page}"><select name="{PAGE_SELECT}">{options}</select><table>{rows}</table></form>'


class SabinanigoAdapterTests(unittest.TestCase):
    def test_lists_non_urbanism_and_urbanism_notices_without_filtering(self):
        html = archive_html(0, [(41, "Bases plaza de Técnico de Medio Ambiente"), (42, "Aprobación inicial del PGOU")])
        rows, page, total = parse_archive_page(html)
        self.assertEqual((page, total), (0, 2))
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["id"], "sabinanigo-sedipualba-41")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-12")
        self.assertEqual(rows[1]["titulo"], "Aprobación inicial del PGOU")

    def test_walks_each_archive_page_and_keeps_union(self):
        first = archive_html(0, [(41, "Bases de empleo público")])
        second = archive_html(1, [(40, "Aprobación de ordenanza")])
        fetched = []

        def get(url):
            fetched.append(url)
            return first

        def post(url, data):
            self.assertEqual(url, ARCHIVE)
            self.assertEqual(data[PAGE_SELECT], "1")
            self.assertEqual(data["__EVENTTARGET"], PAGE_SELECT)
            fetched.append("page-2")
            return second

        rows, pages, complete = _read_archive(get, post)
        self.assertTrue(complete)
        self.assertEqual(pages, 2)
        self.assertEqual([row["documento_id"] for row in rows], ["41", "40"])
        self.assertEqual(fetched, [ARCHIVE, "page-2"])

    def test_year_filters_include_all_pages_and_confirm_empty_years(self):
        seed = archive_html(0, []) .replace("</form>",
            '<select name="ctl00$ctl00$cphM$cph$ddlAño"><option value="2023">2023</option><option value="2024">2024</option></select></form>')
        page0 = archive_html(0, [(61, "Bases plaza administrativa")]).replace("</form>",
            '<select name="ctl00$ctl00$cphM$cph$ddlAño"><option value="2023">2023</option><option value="2024" selected="selected">2024</option></select></form>')
        page1 = archive_html(1, [(60, "Aprobación inicial de ordenanza")]).replace("</form>",
            '<select name="ctl00$ctl00$cphM$cph$ddlAño"><option value="2023">2023</option><option value="2024" selected="selected">2024</option></select></form>')
        visits = []

        def get(url):
            visits.append("get")
            return seed

        def post(url, data):
            if data["__EVENTTARGET"] == "ctl00$ctl00$cphM$cph$ddlAño":
                year = data["ctl00$ctl00$cphM$cph$ddlAño"]
                visits.append(year)
                return '<p>No se han encontrado anuncios</p>' if year == "2023" else page0
            visits.append("page-2")
            return page1

        rows, pages, complete = _read_year_archives(get, post)
        self.assertTrue(complete)
        self.assertEqual(pages, 4)
        self.assertEqual([row["documento_id"] for row in rows], ["61", "60"])
        self.assertEqual(visits, ["get", "2023", "2024", "page-2"])

    def test_current_board_rows_include_dates_without_archive_selector(self):
        html = '<table><tr><td><a href="anuncio.aspx?id=99"><img alt="Convocatoria de pleno" /></a></td><td>01/02/2026 - 20/02/2026</td><td>Convocatoria de pleno</td></tr></table>'
        rows = parse_notice_rows(html, "https://sabinanigo.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_id"], "99")
        self.assertEqual(rows[0]["fecha_fin"], "2026-02-20")

    def test_detail_keeps_explicit_dates_code_and_attachments(self):
        html = '''<html><body><p>Expuesto anteriormente desde el día 12/03/2026 al 20/03/2026</p>
        <h1>Convocatoria de pleno</h1><p>Código de anuncio: 12345</p>
        <h2>Documentos del anuncio</h2><a href="documento.aspx?id=99&amp;modo=guardar">Resolución de convocatoria</a>
        <p>Sello de tiempo 12/03/2026 10:30</p></body></html>'''
        row = parse_detail(html, "https://sabinanigo.sedipualba.es/tablondeanuncios/anuncio.aspx?id=1")
        self.assertEqual(row["codigo_anuncio"], "12345")
        self.assertEqual(row["expuesto_desde"], "2026-03-12")
        self.assertEqual(row["expuesto_hasta"], "2026-03-20")
        self.assertEqual(row["sello_fecha"], "2026-03-12")
        self.assertEqual(row["documentos"][0]["url"], "https://sabinanigo.sedipualba.es/tablondeanuncios/documento.aspx?id=99&modo=guardar")

    def test_normative_mirror_preserves_source_titles_and_undated_status(self):
        html = '''<h1>Textos normativos en tramitación</h1><p>Actualmente no hay ningún texto normativo en tramitación.</p>
        <a href="/documents/1021322/dd430caa-6e23-2328-c5c0-615c38249cde?download=true">Resolución Consulta Pública Reglamento.pdf</a>'''
        rows = parse_normative_documents(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], None)
        self.assertEqual(rows[0]["categoria"], "Textos normativos en tramitación")
        self.assertTrue(rows[0]["url_documento"].startswith("https://"))

    def test_planning_inventory_has_one_verified_pgou_and_real_dates(self):
        html = '''<table><tr><th>headers</th></tr><tr>
        <td>22199</td><td>HUESCA</td><td>Sabiñánigo</td><td>Alto Gállego</td><td>9665</td>
        <td></td><td></td><td>PGOU</td><td>01/03/2006</td><td>17/04/2006</td><td>31/08/2007</td><td>25</td>
        <td><a href="https://www.boa.aragon.es/doc">17/04/2006</a></td></tr></table>'''
        rows = SabinanigoAyuntamientoAdapter.parse_projects(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "2006-03-01")
        self.assertEqual(rows[0]["fecha_publicacion"], "2006-04-17")
        self.assertIsNone(rows[0]["lat"])
        self.assertTrue(rows[0]["documentos"][0]["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
