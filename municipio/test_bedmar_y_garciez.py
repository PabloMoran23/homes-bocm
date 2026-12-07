"""Deterministic tests for Bedmar y Garcíez' Gestiona notice board."""

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">53/2026</td>'
        '<td class="class_folderName">Pagos</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso administrativo</td>'
        '<td class="class_dateFrom">17/11/2026</td></tr>'
    )


class BedmarYGarciezBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        html = "<table>" + _row(
            "a0129784-f3b3-45f8-966e-858b1ef32124", "Aviso a proveedores"
        ) + "</table>"
        rows = read_board(
            "https://bedmargarciez.sedelectronica.es/board/",
            fetch=lambda request: html,
            sleep=lambda _: None,
        ).anuncios

        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso a proveedores")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Pagos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-17")
        self.assertEqual(rows[0]["expediente"], "53/2026")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_reads_all_pages_from_wicket_show_more(self):
        first = (
            "<table>"
            + _row("a0129784-f3b3-45f8-966e-858b1ef32124", "Aviso a proveedores")
            + '</table><a class="more_results" '
            'onclick="wicketAjaxGet(\'/board?cursor=2\')">Mostrar más</a>'
        )
        second = "<table>" + _row(
            "89ec5fab-fb15-482e-ace8-4734ff88409c", "Acta de selección", "Empleo Público"
        ) + "</table>"
        responses = iter((first, second))
        result = read_board(
            "https://bedmargarciez.sedelectronica.es/board/",
            fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso a proveedores", "Acta de selección"])


if __name__ == "__main__":
    unittest.main()
