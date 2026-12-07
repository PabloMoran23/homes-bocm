from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://santistebandelpuerto.sedelectronica.es/board/"


def notice(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/board/preview-document/{doc_id}/"></a></td>
    <td class="class_folderCode">EXP-2026/12</td>
    <td class="class_folderName">Recursos Humanos</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Publicación oficial</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class SantistebanDelPuertoTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self) -> None:
        html = notice("11111111-1111-4111-8111-111111111111", "Bases de selección", "Empleo público", "04/12/2026")
        row = parse_rows(html, BOARD)[0]
        self.assertEqual(row["titulo"], "Bases de selección")
        self.assertEqual(row["categoria"], "Empleo público")
        self.assertEqual(row["expediente"], "EXP-2026/12")
        self.assertEqual(row["procedimiento"], "Recursos Humanos")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertTrue(row["url"].startswith("https://santistebandelpuerto.sedelectronica.es/"))

    def test_reader_visits_next_page_and_unions_notices(self) -> None:
        first = (
            '<div id="board"><table>'
            + notice("11111111-1111-4111-8111-111111111111", "Bases de selección", "Empleo público", "04/12/2026")
            + '</table></div><div class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Más publicaciones</div>'
        )
        second = '<table>' + notice("22222222-2222-4222-8222-222222222222", "Bando de fiestas", "Bandos", "03/12/2026") + '</table>'
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [BOARD, "https://santistebandelpuerto.sedelectronica.es/next-page"])
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bases de selección", "Bando de fiestas"})


if __name__ == "__main__":
    unittest.main()
