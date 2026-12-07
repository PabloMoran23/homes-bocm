import unittest

from municipio.adapters.fuente_alamo import BOARD, PAGE_SELECT, _pages, parse_detail, parse_listing


def listing(page_number: int, title: str, notice_id: int) -> str:
    options = "".join(
        f'<option value="{i}"{" selected=\"selected\"" if i == page_number else ""}>Página {i + 1} de 2</option>'
        for i in range(2)
    )
    return f'''<html><form id="aspnetForm"><select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">{options}</select></form>
    <table><tr class="clickable"><td><a href="/tablondeanuncios/anuncio.aspx?id={notice_id}"><img alt="{title}"></a></td>
    <td><span>{"04/02/2026 - 20/02/2026"}</span></td><td>{title}</td></tr></table></html>'''


class FuenteAlamoParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_documented_dates(self):
        rows, total, selected = parse_listing(
            listing(0, "LISTA PROVISIONAL DE CANDIDATOS A JURADO", 81234), BOARD
        )
        self.assertEqual((total, selected), (2, 0))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "LISTA PROVISIONAL DE CANDIDATOS A JURADO")
        detail = '''<div>Expuesto anteriormente desde el día 04/02/2026 al 20/02/2026
        LISTA PROVISIONAL DE CANDIDATOS A JURADO Código de anuncio: 81234
        Documentos del anuncio <a href="/tablondeanuncios/documento.aspx?id=555&amp;modo=guardar">PDF</a>
        Orden de publicación Sello de tiempo 04/02/2026 10:20</div>'''
        parsed = parse_detail(detail, rows[0])
        self.assertEqual(parsed["fecha_publicacion"], "2026-02-04")
        self.assertEqual(parsed["fecha_fin"], "2026-02-20")
        self.assertEqual(parsed["codigo_anuncio"], "81234")
        self.assertEqual(parsed["adjuntos"][0]["url"], "https://fuente-alamo.sedipualba.es/tablondeanuncios/documento.aspx?id=555&modo=guardar")

    def test_listing_parser_walks_multiple_declared_pages(self):
        first, total, selected = parse_listing(listing(0, "AVISO MUNICIPAL", 901), BOARD)
        second, total_second, selected_second = parse_listing(listing(1, "ACTA DE PLENO", 902), BOARD)
        self.assertEqual((total, selected), (2, 0))
        self.assertEqual((total_second, selected_second), (2, 1))
        self.assertNotEqual(first[0]["id"], second[0]["id"])
        self.assertEqual(second[0]["titulo"], "ACTA DE PLENO")

    def test_paginator_posts_each_declared_page(self):
        class Response:
            def __init__(self, text):
                self.text = text
                self.url = BOARD

            def raise_for_status(self):
                pass

        class Session:
            def __init__(self):
                self.posts = []

            def get(self, url, **kwargs):
                return Response(listing(0, "AVISO MUNICIPAL", 901))

            def post(self, url, data, **kwargs):
                self.posts.append((data["__EVENTTARGET"], data[PAGE_SELECT]))
                return Response(listing(1, "ACTA DE PLENO", 902))

        session = Session()
        rows, pages, truncated = _pages(session, BOARD)
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["901", "902"])
        self.assertEqual(session.posts, [(PAGE_SELECT, "1")])


if __name__ == "__main__":
    unittest.main()
