import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.velilla_del_rio_carrion import (
    URBANISMO_LISTS, parse_municipal_list, parse_planning_page,
)


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Selección de personal</td>'
        '<td class="class_boardCategory">Empleo público</td>'
        '<td class="class_description">Bases de la convocatoria</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<td class="class_dateTo">20/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class VelillaAdapterTests(unittest.TestCase):
    def test_gestiona_keeps_non_urbanism_notice_and_reads_next_page(self):
        board = "https://velilladelriocarrion.sedelectronica.es/board/"
        first = (
            '<table>' + _row('aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa', 'Convocatoria de empleo')
            + '</table><a class="more_results" id="pager">wicketAjaxGet(\'/next\')</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row('bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb', 'Acta de pleno')
            + ']]></component><component id="pager"><![CDATA['
            + '<div id="pager" style="display:none"></div>'
            + ']]></component></ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Convocatoria de empleo", "Acta de pleno"])
        employment = result.anuncios[0]
        self.assertEqual(employment["fecha_publicacion"], "2026-12-06")
        self.assertEqual(employment["fecha_fin"], "2026-12-20")
        self.assertEqual(employment["categoria"], "Empleo público")
        self.assertEqual(employment["procedimiento"], "Selección de personal")
        self.assertTrue(employment["url"].startswith("https://"))

    def test_municipal_urbanism_parser_and_source_lists(self):
        source = URBANISMO_LISTS[0]
        page = '''<article><h2><a href="/aviso/empleo-municipal/">Convocatoria municipal</a></h2>
        <time datetime="2026-12-06T10:00:00+01:00">6 diciembre</time>
        <div class="entry-content">Bases publicadas por el Ayuntamiento.</div></article>'''
        rows = parse_municipal_list(page, source)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://velilladelriocarrion.es/aviso/empleo-municipal/")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(len(URBANISMO_LISTS), 4)
        self.assertIn("?g=10&st=2", URBANISMO_LISTS[2])
        self.assertIn("?g=20", URBANISMO_LISTS[3])

    def test_planning_parser_retains_document_dates_and_pagination(self):
        page = '''<table><tr><th>Tipo</th></tr>
        <tr><td><span title="Planeamiento urbanístico">PU</span></td>
        <td><span title="Normas subsidiarias">NS</span></td>
        <td><a onclick="doGoBoletin('300661', '34199-PU-20250415-300661')">15/04/2025</a></td>
        <td>04/04/2025</td><td>MODIFICACIÓN DE LAS NS</td></tr>
        </table><a onclick="doResults('results',unescape('search.do?pager.offset=15'))">Siguiente</a>'''
        rows, next_query = parse_planning_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-04-15")
        self.assertEqual(rows[0]["fecha_acuerdo"], "2025-04-04")
        self.assertEqual(rows[0]["url_documento"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=300661")
        self.assertIn("pager.offset=15", next_query)


if __name__ == "__main__":
    unittest.main()
