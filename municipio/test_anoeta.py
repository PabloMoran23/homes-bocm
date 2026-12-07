import unittest

from municipio.adapters.anoeta import _date, parse_archive, parse_notice_page


class AnoetaNoticeParserTests(unittest.TestCase):
    def test_archive_exposes_next_page_and_non_urbanism_notice(self):
        page_one = """
        <div class="page-block">
          <div class="col-md-12 mt10"><h3><a href="/es/convocatoria-juez">Convocatoria para elección de Juez de Paz Sustituto</a></h3></div>
        </div>
        <a href="https://www.anoeta.eus/es/seccion/tablon-de-anuncios?page=2">›</a>
        """
        cards, next_pages = parse_archive(page_one, "https://www.anoeta.eus/es/seccion/tablon-de-anuncios")
        self.assertEqual(cards, [("Convocatoria para elección de Juez de Paz Sustituto", "https://www.anoeta.eus/es/convocatoria-juez")])
        self.assertEqual(next_pages, ["https://www.anoeta.eus/es/seccion/tablon-de-anuncios?page=2"])

        page_two = """
        <div class="page-block">
          <div class="col-md-12 mt10"><h3><a href="/es/plan-antifraude">PLAN DE MEDIDAS ANTIFRAUDE</a></h3></div>
        </div>
        <a href="https://www.anoeta.eus/es/seccion/tablon-de-anuncios?page=1">‹</a>
        """
        cards_two, next_two = parse_archive(page_two, "https://www.anoeta.eus/es/seccion/tablon-de-anuncios?page=2")
        self.assertEqual(cards_two[0][0], "PLAN DE MEDIDAS ANTIFRAUDE")
        self.assertEqual(next_two, [])

    def test_non_urbanism_notice_preserves_attachment_without_invented_date(self):
        markup = """
        <div class="page-block"><h1>Convocatoria para elección de Juez de Paz Sustituto</h1>
          <div class="page-content"><p>El Ayuntamiento convoca el proceso para elegir juez de paz sustituto.</p>
            <a href="/files/documents/2026/bases.pdf">Bases de la convocatoria</a>
          </div>
        </div>
        """
        row = parse_notice_page(markup, "https://www.anoeta.eus/es/convocatoria-juez")
        self.assertEqual(row["titulo"], "Convocatoria para elección de Juez de Paz Sustituto")
        self.assertEqual(row["url"], "https://www.anoeta.eus/es/convocatoria-juez")
        self.assertEqual(row["adjuntos"], [{"titulo": "Bases de la convocatoria", "url": "https://www.anoeta.eus/files/documents/2026/bases.pdf"}])
        self.assertNotIn("fecha_publicacion", row)
        self.assertTrue(row["id"].startswith("anoeta-notice-"))

    def test_explicit_dates_are_normalized(self):
        self.assertEqual(_date("2023·01·25"), "2023-01-25")
        self.assertEqual(_date("(12 de enero de 2026)"), "2026-01-12")
        self.assertIsNone(_date("sin fecha de publicación"))


if __name__ == "__main__":
    unittest.main()
