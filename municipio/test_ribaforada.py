import unittest

from municipio.adapters.ribaforada import LIST, RibaforadaAyuntamientoAdapter


class RibaforadaParserTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_date_fields(self):
        html = '''<table><tr><td><a href="anuncio.aspx?id=123">ver</a></td>
        <td>02/03/2026 - 20/03/2026</td><td>Convocatoria de empleo público</td></tr></table>'''
        rows = RibaforadaAyuntamientoAdapter.parse_list(html, LIST)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-03-20")
        self.assertEqual(rows[0]["url"], "https://sedeelectronica.ribaforada.es/tablondeanuncios/anuncio.aspx?id=123")

    def test_unions_rows_from_multiple_pages_by_stable_document_id(self):
        page1 = '<table><tr><td><a href="anuncio.aspx?id=1">x</a></td><td>01/01/2026</td><td>Aviso</td></tr></table>'
        page2 = '<table><tr><td><a href="anuncio.aspx?id=2">x</a></td><td>03/01/2026</td><td>Oferta de empleo</td></tr></table>'
        merged = {row["id"]: row for page in (page1, page2)
                  for row in RibaforadaAyuntamientoAdapter.parse_list(page, LIST)}
        self.assertEqual(set(merged), {"ribaforada-sedipualba-1", "ribaforada-sedipualba-2"})

    def test_extracts_detail_attachments(self):
        html = '<div>Código de anuncio: 123 Sello de tiempo 02/03/2026</div><a href="documento.aspx?id=7&modo=guardar">Bases</a>'
        detail = "https://sedeelectronica.ribaforada.es/tablondeanuncios/anuncio.aspx?id=123"
        parsed = RibaforadaAyuntamientoAdapter.parse_detail(html, detail)
        self.assertEqual(parsed["documento_id"], "123")
        self.assertEqual(parsed["fecha_publicacion"], "2026-03-02")
        self.assertEqual(parsed["documentos"][0]["url"], "https://sedeelectronica.ribaforada.es/tablondeanuncios/documento.aspx?id=7&modo=guardar")


if __name__ == "__main__":
    unittest.main()
