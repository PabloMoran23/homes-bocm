import unittest
from municipio.adapters.becerrea import parse_planning_inventory
from municipio.gestiona_board import read_board


class BecerreaAdapterTests(unittest.TestCase):
    def test_planning_inventory_requires_and_preserves_official_record(self):
        page = '''<table><tr><td>27006</td><td>Becerreá</td>
        <td>Normas subsidiarias de planeamento</td><td>1995-04-28</td>
        <td>Planeamento xeral non adaptado á LOUG</td></tr></table>'''
        [record] = parse_planning_inventory(page)
        self.assertEqual(record["codigo_ine"], "27006")
        self.assertEqual(record["fecha_aprob"], "1995-04-28")
        self.assertEqual(record["url"], "https://siotuga.xunta.gal/siotuga/urb")
        with self.assertRaises(ValueError):
            parse_planning_inventory("<table></table>")

    def test_shared_gestio_reader_collects_notices_across_pages(self):
        base = "https://concellodebecerrea.sedelectronica.gal/board/"

        def row(doc_id, title, description):
            return (f'<tr><td class="class_name">{title}</td>'
                    '<td class="class_folderCode">EXP-1</td>'
                    '<td class="class_folderName">Procedemento Xenérico</td>'
                    '<td class="class_boardCategory">Anuncios</td>'
                    f'<td class="class_description">{description}</td>'
                    f'<a href="/preview-document/{doc_id}"></a></tr>')

        first = ('<table class="AdvertisementBoardListPanel">' +
                 row("11111111-1111-4111-8111-111111111111", "Aviso fiscal", "Padrón de auga") +
                 '</table><a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Máis</a>')
        second = ('<table class="AdvertisementBoardListPanel">' +
                  row("22222222-2222-4222-8222-222222222222", "Proceso selectivo", "Lista provisional") +
                  '</table>')
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(base, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["descripcion"], "Padrón de auga")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[1]["titulo"], "Proceso selectivo")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
