from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.ribamontan_al_monte import RibamontanAlMonteAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(document_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{document_id}"></a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">03/12/2026</td></tr>'''


class RibamontanAlMonteAdapterTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = f'''<table>{_row(first_id, "Calendario fiscal 2027")}</table>
        <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Más</a></div>'''
        second = f'''<ajax-response><component id="result"><![CDATA[<table>{_row(second_id, "Acta de pleno", "Órganos de gobierno")}</table>]]></component></ajax-response>'''
        fetched: list[str] = []

        def fetch(request: Request) -> str:
            fetched.append(request.full_url)
            return first if len(fetched) == 1 else second

        result = read_board(
            "https://ribamontanalmonte.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(fetched), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Calendario fiscal 2027")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.anuncios[1]["titulo"], "Acta de pleno")
        self.assertNotEqual(result.anuncios[0]["id"], result.anuncios[1]["id"])

    def test_adapter_delegates_to_shared_reader(self):
        adapter = RibamontanAlMonteAyuntamientoAdapter(
            slug="ribamontan-al-monte", base_url="https://ribamontanalmonte.sedelectronica.es"
        )
        expected = BoardResult("https://ribamontanalmonte.sedelectronica.es/board/", [], 0, False)
        with patch("municipio.adapters.ribamontan_al_monte.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(expected.board_url), expected)
        reader.assert_called_once_with(expected.board_url, delay_s=0.4, insecure_ssl=False)


if __name__ == "__main__":
    unittest.main()
