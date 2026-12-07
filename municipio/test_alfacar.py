from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.alfacar import AlfacarAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://alfacar.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + "</td>"
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


def page(rows: str, with_more: bool) -> str:
    more = (
        "<div class=\"more_results\" id=\"id26\"><button "
        "onclick=\"wicketAjaxGet('/next',null,null)\">Mostrar más</button></div>"
        if with_more else ""
    )
    return '<table><tbody>' + rows + "</tbody></table>" + more


class AlfacarBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_catalog_fields(self):
        record = parse_rows(
            page(row("11111111-1111-4111-8111-111111111111", "Bando de fiestas", "Bandos y edictos", "Avisos municipales"), False),
            BOARD,
        )[0]
        self.assertEqual(record["titulo"], "Bando de fiestas")
        self.assertEqual(record["categoria"], "Bandos y edictos")
        self.assertEqual(record["procedimiento"], "Avisos municipales")
        self.assertEqual(record["fecha_publicacion"], "2026-12-01")

    def test_reader_follows_additional_board_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        initial = page(row(first_id, "Bando de fiestas", "Bandos y edictos", "Avisos"), True)
        final = (
            '<ajax-response><component id="id26"><![CDATA['
            '<div id="id26" style="display:none"></div>'
            ']]></component><component id="results">'
            + row(second_id, "Aprobación inicial del plan", "Urbanismo", "Planeamiento")
            + "</component></ajax-response>"
        )
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return initial if len(requested) == 1 else final

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos y edictos")
        self.assertEqual(result.anuncios[1]["categoria"], "Urbanismo")

    def test_adapter_delegates_to_shared_reader(self):
        adapter = AlfacarAyuntamientoAdapter("alfacar", {"request_delay_s": 0})
        with patch("municipio.adapters.alfacar.read_board") as mocked:
            adapter.read_anuncios(BOARD)
        mocked.assert_called_once_with(BOARD, delay_s=0.4, insecure_ssl=False)


if __name__ == "__main__":
    unittest.main()
