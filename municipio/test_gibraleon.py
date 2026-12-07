"""Deterministic tests for Gibraleón's shared Gestiona notice capture."""
import unittest
from unittest.mock import patch

from municipio.adapters.gibraleon import GibraleonAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://gibraleon.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procedimiento público</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción oficial</td>
      <td class="class_dateFrom">{date}</td>
    </tr>"""


class GibraleonBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = row(
            "52991979-7438-4abb-a6c9-8e774a20a10e",
            "ANUNCIO DE EMPLEO",
            "Empleo Público",
            "04/12/2026",
        )
        records = parse_rows(html, BOARD)

        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["procedimiento"], "Procedimiento público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(
            notice["url"],
            "https://gibraleon.sedelectronica.es/preview-document/52991979-7438-4abb-a6c9-8e774a20a10e",
        )
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_shared_reader_visits_next_page_and_unions_all_notices(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + row("11111111-1111-4111-8111-111111111111", "BANDO MUNICIPAL", "Bandos", "01/12/2026")
            + '</table><div class="more_results" id="id1c">'
            + '<button onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</button></div>'
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + row("22222222-2222-4222-8222-222222222222", "ANUNCIO DE EMPLEO", "Empleo Público", "02/12/2026")
            + "</table>"
        )
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(visited, [BOARD, "https://gibraleon.sedelectronica.es/next-page"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["categoria"] for notice in result.anuncios}, {"Bandos", "Empleo Público"})

    @patch("municipio.adapters.gibraleon.read_board")
    def test_adapter_delegates_to_shared_reader(self, shared_reader):
        shared_reader.return_value = object()
        adapter = GibraleonAyuntamientoAdapter("gibraleon", config={"request_delay_s": 0.1})
        self.assertEqual(adapter.slug, "gibraleon")
        self.assertIs(adapter.read_anuncios(BOARD), shared_reader.return_value)
        shared_reader.assert_called_once_with(BOARD, insecure_ssl=False, delay_s=0.1)


if __name__ == "__main__":
    unittest.main()
