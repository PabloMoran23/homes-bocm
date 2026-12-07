import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.camporrobles import parse_planning_index


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">03/12/2026</td></tr>'
    )


class CamporroblesTests(unittest.TestCase):
    def test_notice_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        page = '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Acta de escrutinio', 'Elecciones') + '</table>'
        rows = parse_rows(page, 'https://camporrobles.sedelectronica.es/board/')
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]['categoria'], 'Elecciones')
        self.assertEqual(rows[0]['fecha_publicacion'], '2026-12-03')
        self.assertIn('preview-document/11111111-1111-4111-8111-111111111111', rows[0]['url'])

    def test_shared_board_reader_follows_next_page(self):
        first = (
            '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Acta electoral', 'Elecciones') + '</table>'
            '<a class="more_results" id="pager" onclick="wicketAjaxGet(\'../?x=next\')">Más</a>'
        )
        second = ('<ajax-response><component id="items"><![CDATA[' +
                  '<table>' + _row('22222222-2222-4222-8222-222222222222', 'Aviso vecinal', 'Bandos') +
                  '</table>]]></component></ajax-response>')
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            'https://camporrobles.sedelectronica.es/board/',
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row['titulo'] for row in result.anuncios}, {'Acta electoral', 'Aviso vecinal'})

    def test_official_planning_index_rejects_external_links(self):
        html = '<a href="46080-1000-plan/">plan</a><a href="https://example.org/out.pdf">outside</a>'
        rows = parse_planning_index(html, 'https://mediambient.gva.es/auto/urbanismo/reg-planeamiento/4%20VALENCIA/46080%20CAMPORROBLES/')
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]['directory'])
        self.assertIn('46080-1000-plan/', rows[0]['url'])


if __name__ == '__main__':
    unittest.main()
