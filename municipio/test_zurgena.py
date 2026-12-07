from __future__ import annotations

import unittest

from municipio.adapters.zurgena import ZurgenaAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name"><a href="https://zurgena.sedelectronica.es/'
        f'preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1/2026</td>'
        '<td class="class_folderName">Secretaría</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Convocatoria municipal</td>'
        '<td class="class_dateFrom">04/12/2026</td></tr>'
    )


class ZurgenaTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_metadata(self):
        html = '<table>' + _row(
            "0a59b43d-f5dd-47e3-af8b-d168b02614fe",
            "Anuncio convocatoria Comisión de Urbanismo",
            "Anuncios",
        ) + '</table>'
        rows = parse_rows(html, "https://zurgena.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["expediente"], "EXP-1/2026")
        self.assertEqual(rows[0]["procedimiento"], "Secretaría")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("preview-document/0a59b43d", rows[0]["url"])

    def test_shared_reader_follows_multiple_pages(self):
        first_id = "0a59b43d-f5dd-47e3-af8b-d168b02614fe"
        second_id = "66250f1e-7fd8-4f16-a298-fa91791b79e1"
        first = (
            '<table>' + _row(first_id, "Bando de fiestas") + '</table>'
            "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next',null,null)\">Más</a>"
        )
        second = '<table>' + _row(second_id, "Bases de empleo") + '</table>'
        responses = iter((first, second))
        result = read_board(
            "https://zurgena.sedelectronica.es/board/",
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Bando de fiestas", "Bases de empleo"})

    def test_adapter_uses_board_contract(self):
        adapter = ZurgenaAyuntamientoAdapter("zurgena")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
