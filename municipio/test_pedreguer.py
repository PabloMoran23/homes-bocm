import unittest
from urllib.request import Request

from municipio.adapters.pedreguer import parse_planning_pages
from municipio.gestiona_board import parse_rows, read_board


def row(doc_id, title, procedure, category):
    return f'''<tr><td class="class_name">{title}</td><td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">{procedure}</td><td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td><td class="class_dateFrom">01/12/2026</td>
    <a href="/preview-document/{doc_id}"></a></tr>'''


class PedreguerParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        html = row("11111111-1111-4111-8111-111111111111", "Borsa d'ocupació", "Seleccions de Personal", "Ocupació pública")
        records = parse_rows(html, "https://pedreguer.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Ocupació pública")
        self.assertEqual(records[0]["procedimiento"], "Seleccions de Personal")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-01")

    def test_shared_reader_visits_next_page_and_completes(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (row(first_id, "Anunci 1", "General", "Anuncis") +
                 '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next\')">Más</a>')
        second = ('<ajax-response><component id="rows">' + row(second_id, "Anunci 2", "General", "Anuncis") +
                  '</component><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component></ajax-response>')
        requests = []

        def fake_fetch(request: Request):
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board("https://pedreguer.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requests, ["https://pedreguer.sedelectronica.es/board/", "https://pedreguer.sedelectronica.es/next"])

    def test_planning_inventory_has_two_official_records(self):
        html = {
            "https://pedreguer.es/es/informacio-urbanistica/instruments-en-tramitacio/pla-general-estructural":
                '<main><h1>Plan General Estructural</h1><a href="https://drive.google.com/drive/folders/abc">Documentos</a></main>',
            "https://pedreguer.es/es/informacio-urbanistica/instruments-aprovats/pla-parcial-oquins":
                '<main><h1>Plan Parcial Oquins de Uso Industrial</h1><p>Documentación oficial</p></main>',
        }
        rows = parse_planning_pages(html)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://drive.google.com/drive/folders/abc")


if __name__ == "__main__":
    unittest.main()
