"""Regression coverage for Gilena's Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(title: str, document_id: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + document_id + '">Documento</a></td></tr>'
    )


class GilenaBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self) -> None:
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        first = (
            '<html><table>' + _row("Convocatoria de empleo", first_id, "Empleo Público")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/page-2')\"></a></html>"
        )
        second = '<html><table>' + _row("Exposición de ordenanza", second_id, "Normativa") + '</table></html>'
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(
            "https://gilena.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"Convocatoria de empleo", "Exposición de ordenanza"},
        )
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
