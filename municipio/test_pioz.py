import unittest
from urllib.request import Request

from municipio.adapters.pioz import PiozAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://pioz.sedelectronica.es/board/"


def row(doc_id, title, category):
    return f'''<tr><td class="class_name"><a href="https://pioz.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Información pública</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">03/12/2026</td></tr>'''


class PiozAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo")
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(parsed[0]["categoria"], "Empleo")
        self.assertEqual(parsed[0]["procedimiento"], "Información pública")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-03")

    def test_all_pages_are_followed_and_union_is_returned(self):
        first = ("<table>" + row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo")
                 + '''</table><a class="more_results" onclick="wicketAjaxGet('../?page=next',null,null,function(){})">Mostrar más</a>''')
        second = "<table>" + row("22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "Normativa") + "</table>"
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios},
                         {"Convocatoria de empleo", "Aprobación de ordenanza"})

    def test_planning_record_uses_official_document_url_and_no_inferred_date(self):
        records = PiozAyuntamientoAdapter.planning_records()
        self.assertEqual(len(records), 1)
        self.assertTrue(records[0]["url"].startswith("https://"))
        self.assertNotIn("fecha", records[0])


if __name__ == "__main__":
    unittest.main()
