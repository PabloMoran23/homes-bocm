from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.portomarin import PortomarinAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://portomarin.sedelectronica.gal/preview-document/{doc}" title="{title}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedemento</td>
    <td class="class_boardCategory">Outros</td><td class="class_description">Descrición</td>
    <td class="class_dateFrom">02/12/2026</td></tr>'''


class PortomarinAdapterTests(unittest.TestCase):
    def test_adapter_uses_shared_gestiona_board_reader(self):
        expected = BoardResult("https://portomarin.sedelectronica.gal/board/", [], 0, False)
        adapter = PortomarinAyuntamientoAdapter("portomarin")
        with patch("municipio.adapters.portomarin.read_board", return_value=expected) as reader:
            result = adapter.read_anuncios(expected.board_url)
        self.assertIs(result, expected)
        reader.assert_called_once()

    def test_non_urbanism_notice_is_preserved(self):
        page = '<div id="board"><table><tbody>' + _row("11111111-1111-1111-1111-111111111111", "Bases campamento Nadal") + '</tbody></table><div class="emptyTable">'
        rows = __import__("municipio.gestiona_board", fromlist=["parse_rows"]).parse_rows(page, "https://portomarin.sedelectronica.gal/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases campamento Nadal")
        self.assertEqual(rows[0]["categoria"], "Outros")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")

    def test_reader_follows_show_more_and_deduplicates(self):
        first = '<div id="board"><table><tbody>' + _row("11111111-1111-1111-1111-111111111111", "Aviso municipal") + '</tbody></table><a class="more_results" id="pager" href="#" onclick="wicketAjaxGet(\'../?page=2\')">Mostrar máis</a></div>'
        second = '<ajax-response>' + _row("22222222-2222-2222-2222-222222222222", "Bolsa de emprego") + '</ajax-response>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://portomarin.sedelectronica.gal/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Bolsa de emprego")


if __name__ == "__main__":
    unittest.main()
