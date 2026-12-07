import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id, title, category):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_dateFrom">02/12/2026</td>
    <td><a href="/preview-document/{doc_id}">ver</a></td></tr>'''


class BrihuegaBoardTests(unittest.TestCase):
    def test_non_urban_notice_is_preserved(self):
        markup = row("11111111-1111-4111-8111-111111111111", "Bando de fiestas", "Avisos")
        records = parse_rows(markup, "https://brihuega.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Bando de fiestas")
        self.assertEqual(records[0]["categoria"], "Avisos")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-02")

    def test_all_pages_are_read_until_hidden_pager(self):
        first = '''<table>''' + row("11111111-1111-4111-8111-111111111111", "Bando", "Avisos") + '''</table>
        <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Más</a></div>'''
        second = '''<table>''' + row("22222222-2222-4222-8222-222222222222", "Ordenanza", "Normativa") + '''</table>'''
        response = ('<ajax-response><component id="pager">'
                    '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                    '</component></ajax-response>')
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else response.replace(
                '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;',
                ('&lt;table&gt;' + row("22222222-2222-4222-8222-222222222222", "Ordenanza", "Normativa")
                 + '&lt;/table&gt;&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'))

        result = read_board("https://brihuega.sedelectronica.es/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({a["titulo"] for a in result.anuncios}, {"Bando", "Ordenanza"})


if __name__ == "__main__":
    unittest.main()
