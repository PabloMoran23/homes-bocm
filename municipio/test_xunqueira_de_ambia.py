from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedemento de proba</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Aviso público</td>'
        '<td class="class_dateFrom">01/02/2025</td>'
        '<a href="/preview-document/' + doc_id + '">Documento</a></tr>'
    )


class XunqueiraGestionaBoardTests(unittest.TestCase):
    def test_reads_all_notices_and_preserves_source_fields(self):
        doc_id = "12345678-1234-1234-1234-123456789abc"
        page = '<table>' + _row(doc_id, 'Aviso de exemplo') + '</table>'
        result = read_board(
            "https://xunqueiradeambia.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        row = result.anuncios[0]
        self.assertEqual(row["titulo"], "Aviso de exemplo")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["procedimiento"], "Procedemento de proba")
        self.assertEqual(row["fecha_publicacion"], "2025-02-01")
        self.assertTrue(row["url"].startswith("https://"))

    def test_follows_more_page_for_non_urbanism_notice(self):
        first_id = "12345678-1234-1234-1234-123456789abc"
        second_id = "abcdefab-1234-1234-1234-123456789abc"
        first = (
            '<table>' + _row(first_id, 'Aviso de exemplo') + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<table>' + _row(second_id, 'Campamento de verán: listaxe') + '</table>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://xunqueiradeambia.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Aviso de exemplo", "Campamento de verán: listaxe"
        })


if __name__ == "__main__":
    unittest.main()
