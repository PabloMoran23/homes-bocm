"""Deterministic contract tests for the Benalúa de las Villas adapter."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.benalua_de_las_villas import BenaluaDeLasVillasAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://benaluadelasvillas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, description: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-2026/01</td>'
        '<td class="class_folderName">Otros</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


def _page(row: str, more: str | None = None) -> str:
    button = (
        '<div class="more_results" id="pager"><a href="#" '
        'onclick="wicketAjaxGet(\'' + more + '\');">Mostrar más</a></div>'
        if more else ""
    )
    return '<table>' + row + '</table>' + button


class BenaluaAdapterTests(unittest.TestCase):
    def test_notice_reader_uses_shared_gestiona_contract(self):
        expected = BoardResult(BOARD, [{"id": "x"}], 0, False)
        with patch("municipio.adapters.benalua_de_las_villas.read_board", return_value=expected) as reader:
            result = BenaluaDeLasVillasAdapter("benalua-de-las-villas").read_anuncios(BOARD)
        reader.assert_called_once_with(BOARD)
        self.assertIs(result, expected)

    def test_shared_reader_collects_notices_across_pages_without_subject_filter(self):
        ids = (
            "6382cbed-b5ee-4126-9d02-4b4642430f7c",
            "c252247f-317c-4d2e-91a8-9e3d0736f4b8",
            "75a1f5e9-f55d-4bb7-b06b-1999c857d1dc",
        )
        pages = [
            _page(_row(ids[0], "Cifra de electores", "Cifra de electores", "04/12/2026"), "/ajax/2"),
            _page(_row(ids[1], "Lista provisional de candidatos a jurado", "Lista candidatos a jurado", "20/10/2026"), "/ajax/3"),
            _page(_row(ids[2], "Aprobación inicial del planeamiento", "Exposición pública", "02/09/2026")),
        ]
        requested = []

        def fake_fetch(request):
            requested.append(request.full_url)
            return pages[len(requested) - 1]

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)

        self.assertEqual(len(requested), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["descripcion"] for row in result.anuncios], [
            "Cifra de electores", "Lista candidatos a jurado", "Exposición pública"
        ])
        non_urbanism = result.anuncios[1]
        self.assertEqual(non_urbanism["procedimiento"], "Otros")
        self.assertEqual(non_urbanism["categoria"], "Anuncios")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-10-20")
        self.assertTrue(non_urbanism["url"].startswith("https://"))
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)


if __name__ == "__main__":
    unittest.main()
