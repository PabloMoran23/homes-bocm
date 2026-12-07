import unittest
from urllib.parse import parse_qs

from municipio.adapters.valdeganga import (
    ARCHIVE_URL,
    CURRENT_URL,
    RSS_URL,
    ValdegangaAyuntamientoAdapter,
    parse_detail,
    parse_list_page,
)


def listing(ids, page=1, total=1):
    rows = []
    for index, (doc_id, title, dates) in enumerate(ids):
        rows.append(
            f'''<tbody><tr class="clickable"><td><a href="https://valdeganga.sedipualba.es/tablondeanuncios/anuncio.aspx?id={doc_id}">ver</a></td>
            <td><span id="ctl00_ctl00_cphM_cph_repAnuncios_ctl{index:02}_lblFecha">{dates}</span></td><td>{title}</td></tr></tbody>'''
        )
    options = "".join(
        f'<option value="{n}"{" selected=\"selected\"" if n == page - 1 else ""}>Página {n + 1} de {total}</option>'
        for n in range(total)
    )
    return (
        '<form><input type="hidden" name="__VIEWSTATE" value="state" />'
        '<input type="hidden" name="__EVENTVALIDATION" value="event" />'
        + "".join(rows)
        + f'<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select></form>'
    )


class ValdegangaAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_explicit_dates(self):
        page = listing([("42001", "CONVOCATORIA PLENO ORDINARIO", "29/10/2026 - 31/12/2026")])
        records, pages = parse_list_page(page)
        self.assertEqual(pages, 1)
        self.assertEqual(records[0]["titulo"], "CONVOCATORIA PLENO ORDINARIO")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-10-29")
        self.assertEqual(records[0]["fecha_fin"], "2026-12-31")

    def test_detail_exposes_attachment_link(self):
        detail = '''<h2>CONVOCATORIA PLENO ORDINARIO</h2>
        <div class="adjunto" data-clickable-url="documento.aspx?id=900&modo=abrir"><div class="adjunto-titulo">Acta.pdf</div></div>'''
        parsed = parse_detail(detail)
        self.assertEqual(parsed["titulo"], "CONVOCATORIA PLENO ORDINARIO")
        self.assertEqual(parsed["adjuntos"][0]["url"],
                         "https://valdeganga.sedipualba.es/tablondeanuncios/documento.aspx?id=900&modo=abrir")

    def test_capture_visits_and_unions_multiple_archive_pages(self):
        page1 = listing([("101", "CONVOCATORIA PLENO ORDINARIO", "02/12/2026 - 10/12/2026")], total=2)
        page2 = listing([("102", "ANUNCIO DE PADRÓN", "01/11/2026 - 30/11/2026")], page=2, total=2)

        def fake_fetch(request):
            url = request.full_url
            if url == CURRENT_URL:
                return page1
            if url == RSS_URL:
                return "<rss><channel></channel></rss>"
            if request.data:
                form = parse_qs(request.data.decode())
                self.assertEqual(form["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], ["1"])
                return page2
            if url == ARCHIVE_URL:
                return page1
            if "id=101" in url or "id=102" in url:
                return '<h2>Detalle del anuncio</h2><div class="adjunto" data-clickable-url="documento.aspx?id=888&modo=abrir"></div>'
            raise AssertionError(f"Unexpected source request: {url}")

        adapter = ValdegangaAyuntamientoAdapter("valdeganga", {})
        result = adapter.read_anuncios(CURRENT_URL, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"101", "102"})
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertTrue(all(row["id"].startswith("sedipualba-valdeganga-") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
