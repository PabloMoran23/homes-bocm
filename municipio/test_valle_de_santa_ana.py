import unittest

from municipio.adapters.valle_de_santa_ana import parse_bop_page, parse_notice_page


class ValleDeSantaAnaAdapterTests(unittest.TestCase):
    def test_notice_archive_keeps_non_urbanism_posts(self):
        html = '''
        <article class="post" id="post-2075">
          <h2 class="entry-title"><a href="https://valledesantaana.com/bando-cementerio/">BANDO CEMENTERIO MUNICIPAL</a></h2>
          <div class="fusion-post-content-container"><p>Cierre temporal del cementerio.</p></div>
          <div class="fusion-meta-info"><span class="updated">2026-08-03T08:39:18+02:00</span>
            <a rel="category tag" href="https://valledesantaana.com/categoria/otras/">Otras</a></div>
        </article>
        <a href="https://valledesantaana.com/actualidad/page/2/">Siguiente</a>
        '''
        rows, next_page = parse_notice_page(html, "https://valledesantaana.com/actualidad/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO CEMENTERIO MUNICIPAL")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-08-03")
        self.assertEqual(rows[0]["categoria"], "Otras")
        self.assertEqual(next_page, "https://valledesantaana.com/actualidad/page/2/")

    def test_archive_second_page_parses_notice(self):
        html = '''
        <article class="post" id="post-2000">
          <h2 class="entry-title"><a href="/anuncio/">ANUNCIO DE MATRÍCULA</a></h2>
          <div class="fusion-meta-info"><span class="updated">2026-05-01T10:00:00+02:00</span></div>
        </article>
        '''
        rows, next_page = parse_notice_page(html, "https://valledesantaana.com/actualidad/page/2/")
        self.assertEqual(rows[0]["id"], "valle-santa-ana-wp-2000")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-01")
        self.assertIsNone(next_page)

    def test_municipal_bop_list_preserves_notice_number_and_date(self):
        html = '''
        <div><span>07-04-26</span><a href="https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=161774&amp;FechaSolicitada=202604070000">[1059/2026] Bases y convocatoria de dos bolsas</a></div>
        '''
        rows = parse_bop_page(html, "https://valledesantaana.es/bop.php")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-07")
        self.assertEqual(rows[0]["numero_anuncio"], "1059/2026")
        self.assertEqual(rows[0]["url"], "https://www.dip-badajoz.es/bop/ventana_anuncio.php?id_anuncio=161774&FechaSolicitada=202604070000")


if __name__ == "__main__":
    unittest.main()
