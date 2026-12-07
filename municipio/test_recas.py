import unittest
from types import SimpleNamespace
from municipio.adapters.recas import (
    BOARD,
    RecasAyuntamientoAdapter,
    parse_notice_detail,
    parse_notice_list,
    parse_cms_notices,
)


def archive_page(rows, page=1, pages=1):
    body = "".join(
        f'<tr><td><a href="https://recas.sedipualba.es/tablondeanuncios/anuncio.aspx?id={doc}">ver</a></td>'
        f'<td><span>{dates}</span></td><td>{title}</td></tr>'
        for doc, dates, title in rows
    )
    options = "".join(
        f'<option value="{n - 1}"{" selected=\"selected\"" if n == page else ""}>Página {n} de {pages}</option>'
        for n in range(1, pages + 1)
    )
    return f'<form action="./default.aspx"><input type="hidden" name="__VIEWSTATE" value="v"/></form><select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select><table class="gridview"><tbody>{body}</tbody></table>'


class RecasTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_dates(self):
        html = archive_page([
            ("84441", "04/12/2026 - 29/12/2026", "Edicto cancelación garantía definitiva Quality Sport 2014, S.L.")
        ])
        rows, page_count = parse_notice_list(html)
        self.assertEqual(page_count, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "recas-sedipualba-anuncio-84441")
        self.assertEqual(rows[0]["titulo"], "Edicto cancelación garantía definitiva Quality Sport 2014, S.L.")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-29")

    def test_archive_pagination_is_followed_and_union_deduplicates(self):
        first = archive_page([("100", "01/02/2026", "Aviso municipal"), ("101", "02/02/2026", "Edicto fiscal")], 1, 2)
        second = archive_page([("101", "02/02/2026", "Edicto fiscal"), ("102", "03/02/2026", "Acta de pleno")], 2, 2)

        class Adapter(RecasAyuntamientoAdapter):
            def _get(self, url):
                if "anuncio.aspx?id=" in url:
                    return "<html></html>"
                if url == "https://www.recas.es/tablon-de-anuncios":
                    return '<div class="field--name-body">TABLÓN DE ANUNCIOS<ul><li><a href="/uploads/x.pdf">Aviso web</a></li></ul></div>'
                if url == "https://recas.sedipualba.es/tablondeanuncios/default.aspx":
                    return archive_page([("100", "01/02/2026", "Aviso municipal")])
                return first

            def _archive_pages(self, page, url):
                return [first, second], False

        adapter = Adapter("recas")
        result = adapter.read_anuncios(BOARD)
        self.assertFalse(result.truncated)
        archive_ids = {row["documento_id"] for row in result.anuncios if row["origen_fuente"] == "sedipualba_tablon_recas"}
        self.assertEqual(archive_ids, {"100", "101", "102"})
        self.assertEqual(len(result.anuncios), 4)

    def test_public_page_selector_advances_when_server_serves_next_page(self):
        first = archive_page([("200", "01/02/2026", "Anuncio de personal")], 1, 2)
        second = archive_page([("201", "02/02/2026", "Edicto de presupuesto")], 2, 2)

        class FakeSession:
            def post(self, url, data, timeout, headers):
                self.data = data
                return SimpleNamespace(text=second, raise_for_status=lambda: None)

        adapter = RecasAyuntamientoAdapter("recas")
        fake_session = FakeSession()
        adapter.session = fake_session
        pages, truncated = adapter._archive_pages(first, BOARD)
        self.assertFalse(truncated)
        self.assertEqual(len(pages), 2)
        self.assertEqual(fake_session.data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], "1")

    def test_detail_keeps_official_attachment_links(self):
        record = {"url": "https://recas.sedipualba.es/tablondeanuncios/anuncio.aspx?id=7"}
        html = '<div>Expuesto anteriormente desde el día 23/07/2026 al 14/08/2026</div><div class="adjunto"><div class="adjunto-titulo">Bases</div><a href="documento.aspx?id=8&amp;modo=guardar"></a></div>'
        parsed = parse_notice_detail(html, record)
        self.assertEqual(parsed["fecha_publicacion"], "2026-07-23")
        self.assertEqual(parsed["adjuntos"], [{"titulo": "Bases", "url": "https://recas.sedipualba.es/tablondeanuncios/documento.aspx?id=8&modo=guardar"}])

    def test_municipal_archive_page_keeps_all_categories_and_explicit_dates(self):
        html = '<div class="field--name-body"><h2>Tablón de anuncios</h2><ul><li><a href="/uploads/edicto.pdf">04/12/2026 Edicto de cancelación de garantía</a></li><li><a href="https://recas.es/convocatoria/">Bases convocatoria</a></li></ul></div>'
        rows = parse_cms_notices(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["url"], "https://www.recas.es/uploads/edicto.pdf")
        self.assertIsNone(rows[1]["fecha_publicacion"])

    def test_textual_date_is_preserved_without_claiming_publication_date(self):
        html = '<div class="field--name-body">TABLÓN DE ANUNCIOS<ul><li><a href="Resolución de Alcaldía 14 de Agosto de 2017">Resolución publicada el 14 de agosto de 2017</a></li></ul></div>'
        row = parse_cms_notices(html)[0]
        self.assertEqual(row["fechas_mencionadas"], ["2017-08-14"])
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["url"], "https://www.recas.es/tablon-de-anuncios")
        self.assertFalse(row["url_enlace_disponible"])
        self.assertNotIn("adjuntos", row)


if __name__ == "__main__":
    unittest.main()
