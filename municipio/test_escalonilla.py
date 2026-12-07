"""Tests for the Escalonilla Gestiona notice configuration and reader contract."""

import unittest

from municipio.gestiona_board import parse_rows, read_board


class EscalonillaNoticeTests(unittest.TestCase):
    board = "https://escalonilla.sedelectronica.es/board/"

    @staticmethod
    def row(doc_id, title, description=""):
        return (
            '<tr><td class="class_name">' + title + '</td>'
            '<td class="class_folderCode">EXP-1</td>'
            '<td class="class_folderName">Procedimiento</td>'
            '<td class="class_boardCategory">Anuncios</td>'
            '<td class="class_description">' + description + '</td>'
            '<td class="class_dateFrom">02/06/2026</td>'
            '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
        )

    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "00000000-0000-0000-0000-000000000001"
        parsed = parse_rows(self.row(doc_id, "Anuncio de cobranza", "Impuesto municipal"), self.board)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Anuncio de cobranza")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-06-02")
        self.assertEqual(parsed[0]["url"], "https://escalonilla.sedelectronica.es/preview-document/" + doc_id)

    def test_reader_follows_multiple_pages_and_retains_non_urbanism_rows(self):
        first_id = "00000000-0000-0000-0000-000000000011"
        second_id = "00000000-0000-0000-0000-000000000012"
        first = (
            '<table>' + self.row(first_id, "Empleo temporal") + '</table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/page/2\')">Más</a>'
        )
        second = '<table>' + self.row(second_id, "Calendario fiscal") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(self.board, delay_s=0, fetch=fetch)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Empleo temporal", "Calendario fiscal"})


if __name__ == "__main__":
    unittest.main()
