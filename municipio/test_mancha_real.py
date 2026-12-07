"""Deterministic tests for the Mancha Real notice board adapter."""
import unittest
from urllib.request import Request

from municipio.adapters.mancha_real import ManchaRealAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/2026/1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class ManchaRealBoardTests(unittest.TestCase):
    board_url = "https://manchareal.sedelectronica.es/board/"

    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        doc_id = "12345678-1234-1234-1234-123456789abc"
        page = _row(doc_id, "Anuncio de empleo público", "Empleo", "Selección de personal")
        records = parse_rows(page, self.board_url)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Anuncio de empleo público")
        self.assertEqual(records[0]["categoria"], "Empleo")
        self.assertEqual(records[0]["procedimiento"], "Selección de personal")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-01")

    def test_reader_visits_next_page_and_adapter_uses_shared_reader(self):
        first_id = "12345678-1234-1234-1234-123456789abc"
        second_id = "87654321-4321-4321-4321-cba987654321"
        first = (
            '<div id="pager"><a class="more_results" '
            "onclick=\"wicketAjaxGet('/board/page2')\">Mostrar más</a></div>"
            + _row(first_id, "Anuncio de empleo", "Empleo", "Personal")
        )
        second = _row(second_id, "Aprobación de ordenanza", "Normativa", "Ordenanzas")
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            if request.full_url == self.board_url:
                return first
            return '<ajax-response><component id="items">' + second + '</component></ajax-response>'

        result = read_board(self.board_url, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")
        self.assertTrue(callable(ManchaRealAyuntamientoAdapter("mancha-real").read_anuncios))


if __name__ == "__main__":
    unittest.main()
