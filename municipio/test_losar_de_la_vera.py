from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "") -> str:
    cat = f'<td class="class_boardCategory">{category}</td>' if category else ""
    return (
        '<tr><td class="class_name">' + title + '</td>'
        + cat
        + '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class LosarGestionaTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("11111111-1111-1111-1111-111111111111", "Bases auxiliar administrativo", "Empleo")
        rows = parse_rows(page, "https://losardelavera.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases auxiliar administrativo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["url"], "https://losardelavera.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reads_more_page_and_deduplicates(self):
        url = "https://losardelavera.sedelectronica.es/board/"
        first = (
            '<table><tbody><tr><td class="class_name">Primero</td>'
            '<td><a href="/preview-document/11111111-1111-1111-1111-111111111111">Ver</a></td></tr></tbody></table>'
            '<a class="more_results" id="more" href="#" onclick="wicketAjaxGet(\'/more-1\')">Mostrar más</a>'
        )
        second = (
            '<table><tbody>'
            '<tr><td class="class_name">Primero</td><td><a href="/preview-document/11111111-1111-1111-1111-111111111111">Ver</a></td></tr>'
            '<tr><td class="class_name">Bases de subvención</td><td><a href="/preview-document/22222222-2222-2222-2222-222222222222">Ver</a></td></tr>'
            '</tbody></table>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(url, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "Bases de subvención")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
