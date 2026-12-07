"""Deterministic tests for Noalejo's shared Gestiona capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Liquidación</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción de prueba</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="https://noalejo.sedelectronica.es/preview-document/' + doc_id + '">PDF</a></td></tr>'
    )


class NoalejoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        doc_id = "3a15f6c4-fad5-4b6a-ab65-b8e40b38c375"
        rows = parse_rows(
            '<table><tbody>' + _row(doc_id, "Bando basura", "Bandos", "19/11/2026") + '</tbody></table>',
            "https://noalejo.sedelectronica.es/board/",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando basura")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["procedimiento"], "Liquidación")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-19")
        self.assertEqual(rows[0]["url"], f"https://noalejo.sedelectronica.es/preview-document/{doc_id}")
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_shared_reader_follows_additional_pages(self):
        first = (
            '<table>' + _row("3a15f6c4-fad5-4b6a-ab65-b8e40b38c375", "Bando basura", "Bandos", "19/11/2026")
            + """</table><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>"""
        )
        second = '<table>' + _row("77c701a3-f8b0-4f7c-94dc-78134ffd4fa0", "Ayuda concedida", "Ayudas y Subvenciones", "16/11/2026") + '</table>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://noalejo.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("/next", calls[1])
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Bandos", "Ayudas y Subvenciones"})


if __name__ == "__main__":
    unittest.main()
