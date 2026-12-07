"""Deterministic Bienvenida/shared Gestiona board contract tests."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://bienvenida.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str, day: int) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">12/2026</td>'
        + '<td class="class_folderName">' + procedure + '</td>'
        + '<td class="class_boardCategory">' + category + '</td>'
        + '<td class="class_description">Public notice description</td>'
        + '<td class="class_dateFrom">' + f'{day:02d}/10/2026' + '</td></tr>'
    )


class BienvenidaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self) -> None:
        doc_id = "49686c6b-8e8c-437d-9e03-a3fce5f826cd"
        page = '<table>' + _row(
            doc_id, "Acta electoral", "Anuncios", "Elecciones", 30
        ) + '</table>'
        rows = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None).anuncios
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_id"], doc_id)
        self.assertEqual(rows[0]["titulo"], "Acta electoral")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Elecciones")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-30")
        self.assertEqual(
            rows[0]["url"],
            "https://bienvenida.sedelectronica.es/preview-document/" + doc_id,
        )

    def test_reads_all_pages_without_filtering_categories(self) -> None:
        first_id = "49686c6b-8e8c-437d-9e03-a3fce5f826cd"
        second_id = "432c6df9-e081-478f-9a7c-76f036fd9037"
        first = (
            '<table>' + _row(first_id, "Acta electoral", "Anuncios", "Elecciones", 30)
            + """</table><a class="more_results" onclick="wicketAjaxGet('/next-page')">Más</a>"""
        )
        second = '<table>' + _row(
            second_id, "Publicidad plan empleo", "Subvenciones", "Ayudas", 7
        ) + '</table>'
        requested: list[str] = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-10-07")
        self.assertEqual(requested[1], "https://bienvenida.sedelectronica.es/next-page")


if __name__ == "__main__":
    unittest.main()
