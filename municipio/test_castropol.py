import unittest
from urllib.request import Request

from municipio.adapters.castropol import parse_inventory
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://castropol.sedelectronica.es/board/"


def row(document_id, title, procedure, date):
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">' + procedure + "</td>"
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + title + " descripción</td>"
        '<td class="class_dateFrom">' + date + "</td>"
        '<a href="/preview-document/' + document_id + '">documento</a></tr>'
    )


class CastropolBoardTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_attachment_without_invented_date(self):
        source = "https://www.castropol.es/plan-general-de-urbanismo"
        html = """
        <h1>Plan General de Urbanismo</h1>
        <a href="/documents/123/0/normativa.pdf">Normativa</a>
        <a href="https://example.org/other.pdf">External document</a>
        """
        record = parse_inventory(html, source, "Plan General de Urbanismo", "plan_general")
        self.assertEqual(record["fecha"], None)
        self.assertEqual(record["documentos"], [{
            "titulo": "Normativa", "url": "https://www.castropol.es/documents/123/0/normativa.pdf"
        }])

    def test_parser_keeps_non_urbanism_notice_and_original_fields(self):
        html = row(
            "c8732875-d201-4f96-9a17-cc02cf854162",
            "Nombramiento funcionaria interina",
            "Selecciones de Personal y Provisiones de Puestos",
            "30/11/2026",
        )
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Nombramiento funcionaria interina")
        self.assertEqual(record["procedimiento"], "Selecciones de Personal y Provisiones de Puestos")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["fecha_publicacion"], "2026-11-30")
        self.assertEqual(record["url"], "https://castropol.sedelectronica.es/preview-document/c8732875-d201-4f96-9a17-cc02cf854162")

    def test_reader_follows_more_publications_to_second_page(self):
        first = (
            '<table>' + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo",
                            "Selecciones de Personal", "01/12/2026") + "</table>"
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/page-two\')">Más publicaciones</a>'
        )
        second = '<table>' + row("00000000-0000-0000-0000-000000000002", "Aprobación inicial del presupuesto",
                                 "Elaboración y Aprobación del Presupuesto", "02/12/2026") + "</table>"
        responses = [first, second]
        requests_seen = []

        def fetch(request: Request) -> str:
            requests_seen.append(request.full_url)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], [
            "Convocatoria de empleo", "Aprobación inicial del presupuesto"
        ])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
