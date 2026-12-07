"""Deterministic tests for Tuéjar's official notice board reader."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.tuejar import TuejarAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción de ' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + document_id + '">Documento</a></tr>'
    )


class TuejarBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        board_url = "https://tuejar.sedelectronica.es/board/"
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Acta de selección", "Empleo Público", "02/12/2026")
            + '</tbody></table><a class="more_results" '
            'href="javascript:wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _row(
            "22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto", "Hacienda", "03/12/2026"
        ) + "</tbody></table>"
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(board_url, fetch=fetch, sleep=lambda _delay: None, delay_s=0)

        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        employment = by_title["Acta de selección"]
        self.assertEqual(employment["categoria"], "Empleo Público")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(
            employment["url"],
            "https://tuejar.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_adapter_returns_shared_board_result(self):
        result = BoardResult(
            board_url="https://tuejar.sedelectronica.es/board/",
            anuncios=[{
                "id": "notice-1", "titulo": "Edicto",
                "url": "https://tuejar.sedelectronica.es/preview-document/notice-1",
            }],
            clicks=0,
            truncated=False,
        )
        adapter = TuejarAyuntamientoAdapter("tuejar", {})
        preview = '<iframe src="/preview/pdf/notice.pdf"></iframe>'
        with patch("municipio.adapters.tuejar.read_board", return_value=result) as reader, patch(
            "municipio.adapters.tuejar.fetch_text", return_value=preview
        ):
            actual = adapter.read_anuncios(result.board_url)
        self.assertEqual(actual, result)
        self.assertEqual(
            actual.anuncios[0]["adjuntos"],
            ["https://tuejar.sedelectronica.es/preview/pdf/notice.pdf"],
        )
        reader.assert_called_once_with(result.board_url, delay_s=0.4, insecure_ssl=False)


if __name__ == "__main__":
    unittest.main()
