import unittest

from municipio.adapters.valdestillas import parse_planning_page
from municipio.gestiona_board import parse_rows, read_board


def _notice(doc_id, title, date_text):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-7</td>
    <td class="class_folderName">Selección de personal</td>
    <td class="class_boardCategory">Empleo público</td>
    <td class="class_dateFrom">{date_text}</td>
    <td class="class_description">Aviso de prueba</td>
    <td><a href="/preview-document/{doc_id}">ver</a></td></tr>'''


class ValdestillasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        row = parse_rows(
            _notice("12345678-1234-1234-1234-123456789012", "Lista provisional plaza administrativo", "03/12/2026"),
            "https://valdestillas.sedelectronica.es/board/",
        )[0]
        self.assertIn("administrativo", row["titulo"].lower())
        self.assertEqual(row["categoria"], "Empleo público")
        self.assertEqual(row["fecha_publicacion"], "2026-12-03")
        self.assertEqual(row["url"], "https://valdestillas.sedelectronica.es/preview-document/12345678-1234-1234-1234-123456789012")

    def test_all_pages_are_read_and_deduplicated(self):
        first = '<table><tbody>' + _notice("12345678-1234-1234-1234-123456789012", "Aviso uno", "01/12/2026") + '''</tbody></table>
        <a class="more_results" id="more" href="/next" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '<table><tbody>' + _notice("22345678-1234-1234-1234-123456789012", "Aviso dos", "02/12/2026") + '</tbody></table>'
        responses = iter((first, second))
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return next(responses)

        result = read_board(
            "https://valdestillas.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Aviso uno", "Aviso dos"})


class ValdestillasPlanningTests(unittest.TestCase):
    def test_planning_fields_and_document_link(self):
        page = '''<table class="cuadroAplicacion"><tr><th>headers</th></tr>
        <tr><td><span title="Planeamiento urbanístico">PU</span></td>
        <td><span title="Normas Urbanísticas Municipales">NUM</span></td>
        <td><a onclick="doGoBoletin('301477', '47182-PU-20260408-301477')">08/04/2026</a></td>
        <td>06/03/2026</td><td>Modificación de las NUM</td>
        <td><a href="/PlanPublica/ldoc_files.do?cDocId=301477">archivos</a></td></tr></table>'''
        records = parse_planning_page(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2026-04-08")
        self.assertEqual(records[0]["fecha_acuerdo"], "2026-03-06")
        self.assertEqual(records[0]["categoria_original"], "Planeamiento urbanístico")
        self.assertEqual(records[0]["url_documento"], "https://servicios.jcyl.es/PlanPublica/ldoc_files.do?cDocId=301477")


if __name__ == "__main__":
    unittest.main()
