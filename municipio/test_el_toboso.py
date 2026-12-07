"""Deterministic tests for El Toboso's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://eltoboso.sedelectronica.es/board/"


def notice(doc_id: str, title: str, procedure: str, category: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_folderName">{procedure}</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_dateFrom">03/12/2026</td></tr>'
    )


class ElTobosoGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_published_metadata(self) -> None:
        doc_id = "54d83cac-8417-46a9-9f97-7375acb121b8"
        row = parse_rows(
            notice(doc_id, "Anuncio de aprobación de presupuesto", "Modificaciones Presupuestarias", "Presupuesto"),
            BOARD,
        )[0]
        self.assertEqual(row["titulo"], "Anuncio de aprobación de presupuesto")
        self.assertEqual(row["procedimiento"], "Modificaciones Presupuestarias")
        self.assertEqual(row["categoria"], "Presupuesto")
        self.assertEqual(row["fecha_publicacion"], "2026-12-03")
        self.assertTrue(row["url"].startswith("https://eltoboso.sedelectronica.es/preview-document/"))

    def test_reader_follows_more_publications_and_deduplicates(self) -> None:
        first_id = "54d83cac-8417-46a9-9f97-7375acb121b8"
        second_id = "695b1bc1-a154-479f-b9c6-558e33c27b87"
        first = (
            '<table><tbody>'
            + notice(first_id, "Aviso municipal", "Edictos", "Información pública")
            + "</tbody></table><a class=\"more_results\" onclick=\"wicketAjaxGet('/more')\">Más</a>"
        )
        second = '<table><tbody>' + notice(second_id, "Subvención deportiva", "Subvenciones", "Deportes") + '</tbody></table>'
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://eltoboso.sedelectronica.es/more"])
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
