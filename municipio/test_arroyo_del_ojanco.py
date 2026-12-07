import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://arroyodelojanco.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name"><a href="'
        f"{BOARD}preview-document/{document_id}"
        f'">{title}</a></td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Descripción</td>'
        f'<td class="class_dateFrom">{published}</td></tr>'
    )


class GestionaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        first = (
            '<table><tbody>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo", "04/12/2026")
            + '</tbody></table><a class="more_results" '
            'onclick="wicketAjaxGet(\'../?page=2\')">Más</a>'
        )
        second = (
            '<ajax-response><component id="id11"><![CDATA['
            + _row("00000000-0000-0000-0000-000000000002", "Aprobación de ordenanza", "Normativa", "03/12/2026")
            + ']]></component></ajax-response>'
        )
        requested = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")
        self.assertIn("page=2", requested[1])

    def test_empty_or_invalid_date_is_not_invented(self):
        result = read_board(
            BOARD,
            fetch=lambda _: (
                '<table><tbody>'
                + _row("00000000-0000-0000-0000-000000000003", "Aviso", "Otros", "31/02/2026")
                + '</tbody></table>'
            ),
            delay_s=0,
        )
        self.assertIsNone(result.anuncios[0].get("fecha_publicacion"))


if __name__ == "__main__":
    unittest.main()
