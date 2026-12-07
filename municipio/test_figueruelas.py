"""Deterministic parser and pagination checks for the Figueruelas source."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://figueruelas.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "Empleo Público") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">124/2026</td>'
        '<td class="class_folderName">Selecciones de Personal y Provisiones de Puestos</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">03/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class FigueruelasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_metadata(self):
        page = row("e69b5838-c45c-408a-8160-19b317375464", "Convocatoria de empleo", "Empleo Público")
        [notice] = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_collects_all_pages(self):
        calls = []
        first = (
            '<table>' + row("e69b5838-c45c-408a-8160-19b317375464", "Aviso uno") + '</table>'
            "<a class=\"more_results\" onclick=\"wicketAjaxGet('/more')\">Mostrar más</a>"
        )
        second = '<table>' + row("130bd127-ae87-4c54-8629-5f1cc4444939", "Aviso dos", "Normativa") + '</table>'

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
