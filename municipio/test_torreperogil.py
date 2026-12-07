import unittest

from municipio.adapters.torreperogil import parse_archive
from municipio.gestiona_board import parse_rows, read_board


class TorreperogilAdapterTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_notice_and_date(self):
        rows = parse_archive('''<main><h2>Bandos</h2><a href="/wp-content/uploads/bando.pdf">22/06/2016 – BANDO AYUDAS A LA CONTRATACIÓN</a></main>''')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2016-06-22")
        self.assertIn("BANDO AYUDAS", rows[0]["titulo"])

    def test_gestiona_reader_follows_pagination(self):
        first = '''<table><tr><td class="class_name">Anuncio empleo</td><td class="class_folderCode">1/2026</td><td class="class_boardCategory">Empleo Público</td></tr></table><a class="more_results" id="more" onclick="wicketAjaxGet('/more')">Mostrar más</a>'''
        second = '''<ajax-response><component id="table"><![CDATA[<table><tr><td class="class_name">Bando fiestas</td><td class="class_folderCode">2/2026</td><td class="class_boardCategory">Bandos</td></tr></table>]]></component></ajax-response>'''
        calls = []
        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board("https://torreperogil.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Bando fiestas")

    def test_parse_rows_retains_category_and_procedure(self):
        rows = parse_rows('<table><tr><td class="class_name">Oferta</td><td class="class_folderName">Selección</td><td class="class_boardCategory">Empleo Público</td></tr></table>', "https://torreperogil.sedelectronica.es/board/")
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["procedimiento"], "Selección")


if __name__ == "__main__":
    unittest.main()
