from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class SantiagoPontonesBoardTests(unittest.TestCase):
    board = "https://santiagopontones.sedelectronica.es/board/"

    def test_keeps_non_urbanism_notice_and_original_category(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Resolución de subvención", "Ayudas y Subvenciones")
        records = parse_rows(page, self.board)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-01")
        self.assertTrue(records[0]["url"].startswith("https://santiagopontones.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_until_show_more_ends(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>' + _row(first_id, "Acta del tribunal", "Anuncios") + '</tbody></table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/page/next\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _row(second_id, "Bando", "Bandos") + '</tbody></table>'
        responses = iter([first, second])
        result = read_board(self.board, delay_s=0, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Bandos"})


if __name__ == "__main__":
    unittest.main()
