import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.santa_cristina_d_aro import parse_archive_page


def row(doc_id, title, category):
    return f'''<tr><td class="class_name"><a href="https://santacristina.eadministracio.cat/preview-document/{doc_id}">{title}</a></td><td class="class_folderCode">{doc_id[:4]}</td><td class="class_folderName">Procediment</td><td class="class_boardCategory">{category}</td><td class="class_description">Descripció</td><td class="class_dateFrom">03/12/2026</td></tr>'''


class SantaCristinaBoardTests(unittest.TestCase):
    def test_archive_preserves_non_urbanism_category_and_dates(self):
        rows = parse_archive_page({"edictes": [{
            "id_edicte": "abc-123", "titol": "Convocatòria de subvencions",
            "descripcio": "Bases obertes", "data_publicacio": "2026-12-03",
            "data_retirada": "2026-12-20", "tags": ["ACTIU"],
            "classificacions": [{"concepte": "Subvencions", "categoria": "AJUDES", "subcategoria": None}],
        }]})
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "AJUDES")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-20")
        self.assertIn("Convocatòria", rows[0]["titulo"])

    def test_reads_non_urbanism_notice_and_next_page(self):
        first = '<table class="AdvertisementBoardListPanel">' + row("11111111-1111-4111-8111-111111111111", "Convocatòria de subvencions", "Ajudes i Subvencions") + '</table><div class="more_results" id="pager"><a href="/next">Veure més</a><script>wicketAjaxGet("/next")</script></div>'
        second = '<table class="AdvertisementBoardListPanel">' + row("22222222-2222-4222-8222-222222222222", "Aprovació inicial del pressupost", "Anuncis") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://santacristina.eadministracio.cat/board", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Ajudes i Subvencions")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertIn("Convocatòria de subvencions", result.anuncios[0]["titulo"])


if __name__ == "__main__":
    unittest.main()
