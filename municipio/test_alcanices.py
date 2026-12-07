import unittest

from municipio.adapters.alcanices import parse_plau
from municipio.gestiona_board import parse_rows, read_board


class AlcanicesAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table><tr>
          <td class="class_name"><a href="https://alcanices.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111">BOP Juez de Paz Sustituto</a></td>
          <td class="class_folderCode">418/2026</td>
          <td class="class_folderName">Juzgado de Paz</td>
          <td class="class_boardCategory">Anuncios</td>
          <td class="class_description">JUEZ DE PAZ SUSTITUTO</td>
          <td class="class_dateFrom">16/11/2026</td>
        </tr></table>'''
        rows = parse_rows(page, "https://alcanices.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BOP Juez de Paz Sustituto")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(rows[0]["expediente"], "418/2026")

    def test_gestiona_reader_visits_next_page_and_unions_rows(self):
        first = '''<table>
          <tr><td class="class_name"><a href="/preview-document/11111111-1111-4111-8111-111111111111">Notice one</a></td></tr>
        </table><a class="more_results" onclick="wicketAjaxGet('/next', null);">Más publicaciones</a>'''
        second = '''<table>
          <tr><td class="class_name"><a href="/preview-document/22222222-2222-4222-8222-222222222222">Notice two</a></td></tr>
        </table>'''
        visited = []

        def fake_fetch(request):
            visited.append(request.full_url)
            return second if request.full_url.endswith("/next") else first

        result = read_board(
            "https://alcanices.sedelectronica.es/board/",
            delay_s=0,
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Notice one", "Notice two"])
        self.assertEqual(len(visited), 2)

    def test_plau_parser_preserves_record_id_and_dates(self):
        page = '''<table><tr>
          <td><span>PU</span></td><td><span>NUM</span></td>
          <td><a onclick="doGoBoletin('300706', '49003-PU-20250508-300706')">08/05/2025</a></td>
          <td>03/04/2025</td><td>NORMAS URBANÍSTICAS MUNICIPALES.</td>
          <td><a href="/PlanPublica/openDocuIndice.do?cDocId=300706">Documentos</a></td>
        </tr></table>'''
        records = parse_plau(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "alcanices-plau-300706")
        self.assertEqual(records[0]["fecha_publicacion"], "2025-05-08")
        self.assertEqual(records[0]["fecha_acuerdo"], "2025-04-03")
        self.assertEqual(records[0]["url_documento"], "https://servicios.jcyl.es/PlanPublica/openDocuIndice.do?cDocId=300706")


if __name__ == "__main__":
    unittest.main()
