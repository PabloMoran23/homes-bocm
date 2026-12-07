import unittest
from municipio.adapters.los_navalmorales import _legacy_records
from municipio.gestiona_board import read_board


class LosNavalmoralesAdapterTests(unittest.TestCase):
    def test_extracts_non_urban_notice_from_official_archive(self):
        page = """
        <title>Tablón de anuncios</title>
        <div class="com-content-article__body">
          <p>BOLSA DE EMPLEO</p>
          <p>Bolsa de trabajo para contratación temporal, Bases <a href="/images/bases.pdf">Aquí.</a></p>
        </div>
        """
        rows = _legacy_records(page, "https://www.losnavalmorales.es/lista")
        self.assertEqual(len(rows), 1)
        self.assertIn("contratación temporal", rows[0]["titulo"])
        self.assertEqual(rows[0]["url"], "https://www.losnavalmorales.es/images/bases.pdf")
        self.assertNotIn("fecha_publicacion", rows[0])

    def test_duplicates_in_legacy_lists_share_stable_notice_identity(self):
        tablón = '''<title>Tablón</title><div class="com-content-article__body">
          <p>Contratacion Temporada de Verano 2015 de TRES TAQUILLEROS, Bases
          <a href="/images/TAQUILLEROS.pdf">Aquí</a></p></div>'''
        bando = '''<title>Bandos</title><div class="com-content-article__body">
          <p>BANDO TAQUILLEROS PISCINA MUNICIPAL
          <a href="/images/bandos/BANDOTAQUILLEROS.pdf">Bando</a></p></div>'''
        first = _legacy_records(tablón, "https://www.losnavalmorales.es/tablon")[0]
        second = _legacy_records(bando, "https://www.losnavalmorales.es/bandos")[0]
        self.assertEqual(first["id"], second["id"])

    def test_shared_gestiona_reader_visits_next_page(self):
        first = '''<table><tr><td class="class_name">Aviso general</td>
          <td class="class_description">Primera página</td></tr></table>
          <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Más</a></div>'''
        second = '''<ajax-response><component id="rows"><![CDATA[
          <table><tr><td class="class_name">Aviso general 2</td>
          <td class="class_description">Segunda página</td></tr></table>
        ]]></component></ajax-response>'''
        responses = iter((first, second))

        def fake_fetch(_request):
            return next(responses)

        result = read_board("https://example.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _delay: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)


if __name__ == "__main__":
    unittest.main()
