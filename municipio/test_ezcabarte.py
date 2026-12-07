import unittest

from municipio.adapters.ezcabarte import parse_archive, parse_board


class EzcabarteParserTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_and_explicit_exposure_dates(self):
        html = """
        <div id="ctl00_ctl00_cphM_cph_pnlAnuncios">
          <table><tbody><tr><td><a href="anuncio.aspx?id=24277">open</a></td>
          <td><span>11/06/2026 - 31/12/2026</span></td>
          <td>BANDO SOLICITUD USO ESPACIO PÚBLICO PARA TERRAZAS</td></tr></tbody></table>
        </div>"""
        rows = parse_board(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "ezcabarte-sedipualba-24277")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-11")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")
        self.assertIn("BANDO", rows[0]["titulo"])

    def test_archive_follows_next_page_and_preserves_original_category(self):
        first = """
        <article><h3><a href="https://ezcabarte.animsa.es/anuncios/bando-terrazas/">Bando terrazas</a></h3>
        <div class="pieNoticia"><a href="/anuncios-type/otros/">Otros</a><span class="pull-right">11-06-2026</span></div></article>
        <a class="next page-numbers" href="/anuncios/page/2/">Siguiente</a>"""
        second = """
        <article><h3><a href="https://ezcabarte.animsa.es/anuncios/presupuesto/">Aprobación del presupuesto</a></h3>
        <div class="pieNoticia"><a href="/anuncios-type/acuerdos-y-resoluciones-municipales/">Acuerdos municipales</a><span class="pull-right">02-01-2026</span></div></article>"""
        rows1, next_url = parse_archive(first, "https://ezcabarte.animsa.es/anuncios/")
        rows2, next_page = parse_archive(second, next_url)
        self.assertEqual(next_url, "https://ezcabarte.animsa.es/anuncios/page/2/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows1 + rows2), 2)
        self.assertEqual(rows1[0]["categoria"], "Otros")
        self.assertEqual(rows2[0]["fecha_publicacion"], "2026-01-02")
        self.assertNotEqual(rows1[0]["id"], rows2[0]["id"])


if __name__ == "__main__":
    unittest.main()
