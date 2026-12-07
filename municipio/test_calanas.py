import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.calanas import parse_planning_page


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/02/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class CalanasAdapterTests(unittest.TestCase):
    def test_planning_page_extracts_pgou_documents(self):
        document_id = "12345678-1234-1234-1234-123456789abc"
        page = (
            "<html><body><h2>7.1.1 PLAN GENERAL DE ORDENACIÓN URBANÍSTICA</h2>"
            f'<a href="/preview-document/{document_id}">Anuncio PGOU</a>'
            "</body></html>"
        )
        record, = parse_planning_page(page)
        self.assertEqual(record["codigo_ine"], "21017")
        self.assertEqual(record["fecha_publicacion"], None)
        self.assertEqual(record["documentos"][0]["url"],
                         "https://calanas.sedelectronica.es/preview-document/" + document_id)

    def test_gestiona_board_unions_multiple_pages_without_filtering(self):
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        first = (
            '<table><tbody>' + _row(first_id, "ANUNCIO DE EMPLEO") + "</tbody></table>"
            '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _row(second_id, "BANDO DE FIESTAS") + "</tbody></table>"
        responses = iter((first, second))
        result = read_board(
            "https://calanas.sedelectronica.es/board/",
            fetch=lambda request: next(responses),
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios},
                         {"ANUNCIO DE EMPLEO", "BANDO DE FIESTAS"})
        self.assertTrue(all(row["fecha_publicacion"] == "2026-02-01" for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
