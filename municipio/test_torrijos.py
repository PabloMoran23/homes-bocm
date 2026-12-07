import unittest

from municipio.adapters.torrijos import parse_detail_page, parse_listing_page


def listing(title, ident, dates, category="Anuncios"):
    return f'''<div class="card"><div class="card-header">{category}</div><table><tr>
      <td><a href="./Tablon.do?action=verAnuncio&id={ident}" title="+ info">detalle</a></td>
      <td>{title}</td><td>Periodo: {dates}</td>
      </tr></table></div>'''


class TorrijosParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_title_group_and_dates(self):
        html = listing("BASES REGULADORAS SUBVENCIONES CULTURALES", "abc123", "02/03/2026 - 01/04/2026", "Subvenciones")
        records, pages = parse_listing_page(html, "https://torrijos.toledo.gob.es/eAdmin/Tablon.do?action=inicioTablon")
        self.assertEqual(pages, [])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "BASES REGULADORAS SUBVENCIONES CULTURALES")
        self.assertEqual(records[0]["categoria"], "Subvenciones")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-03-02")
        self.assertEqual(records[0]["fecha_fin"], "2026-04-01")
        self.assertEqual(records[0]["url"], "https://torrijos.toledo.gob.es/eAdmin/Tablon.do?action=verAnuncio&id=abc123")

    def test_listing_pagination_finds_next_page(self):
        first = listing("Anuncio de becas", "one", "01/01/2026 - 10/01/2026") + '<a rel="next" href="?page=2">Siguiente</a>'
        second = listing("Edicto de exposición pública", "two", "11/01/2026 - 20/01/2026", "Edictos")
        base = "https://torrijos.toledo.gob.es/eAdmin/Tablon.do?action=verAnuncios"
        rows1, next_pages = parse_listing_page(first, base)
        rows2, next_pages2 = parse_listing_page(second, "https://torrijos.toledo.gob.es/eAdmin/Tablon.do?action=verAnuncios&page=2")
        self.assertEqual(next_pages, ["https://torrijos.toledo.gob.es/eAdmin/Tablon.do?page=2"])
        self.assertEqual(len(rows1 + rows2), 2)
        self.assertEqual(rows2[0]["categoria"], "Edictos")
        self.assertEqual(next_pages2, [])

    def test_detail_metadata_and_attachment_url(self):
        html = '''<table><tr><td>Identificador</td><td>EXP-12</td></tr>
          <tr><td>GRUPO</td><td>Subvenciones</td></tr>
          <tr><td>Descripción</td><td>Información pública para ayudas.</td></tr>
          <tr><td>Fecha inicio publicación</td><td>05/06/2026 00:00</td></tr>
          <tr><td>Fecha fin publicación</td><td>07/06/2026 23:59</td></tr></table>
          <a title="ver documento" href="javascript:abrirOriginal('ABC=')">PDF</a>'''
        detail = parse_detail_page(html, "https://torrijos.toledo.gob.es/eAdmin/Tablon.do?action=verAnuncio&id=abc")
        self.assertEqual(detail["expediente"], "EXP-12")
        self.assertEqual(detail["categoria"], "Subvenciones")
        self.assertEqual(detail["descripcion"], "Información pública para ayudas.")
        self.assertEqual(detail["fecha_publicacion"], "2026-06-05")
        self.assertEqual(detail["fecha_fin"], "2026-06-07")
        self.assertTrue(detail["adjuntos"][0]["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
