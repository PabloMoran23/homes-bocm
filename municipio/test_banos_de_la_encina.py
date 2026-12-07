from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.banos_de_la_encina import BanosDeLaEncinaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://banosdelaencina.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class BanosDeLaEncinaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self) -> None:
        first_url = "https://banosdelaencina.sedelectronica.es/board/"
        first = (
            '<div id="results"><table><tbody>'
            + _row("11111111-1111-1111-1111-111111111111", "Bases bolsa de empleo", "Empleo Público", "Selecciones", "03/04/2026")
            + "</tbody></table></div>"
            + '<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'/more-one\', null)">Mostrar más</button></div>'
        )
        second = (
            '<div id="results"><table><tbody>'
            + _row("22222222-2222-2222-2222-222222222222", "Bando de fiestas locales", "Bandos", "Información municipal", "04/04/2026")
            + "</tbody></table></div>"
        )
        visited: list[str] = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(first_url, delay_s=0, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Bando de fiestas locales")
        self.assertEqual(result.anuncios[1]["categoria"], "Bandos")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-04-04")
        self.assertTrue(result.anuncios[1]["id"].startswith("gestiona-"))

    def test_adapter_delegates_to_shared_reader(self) -> None:
        adapter = BanosDeLaEncinaAyuntamientoAdapter("banos-de-la-encina", {"request_delay_s": 0})
        from municipio import gestiona_board

        expected = gestiona_board.BoardResult("https://banosdelaencina.sedelectronica.es/board/", [], 0, False)
        with patch("municipio.adapters.banos_de_la_encina.read_board", return_value=expected) as reader:
            result = adapter.read_anuncios(expected.board_url)
        self.assertIs(result, expected)
        reader.assert_called_once_with(expected.board_url, delay_s=0.0)


if __name__ == "__main__":
    unittest.main()
