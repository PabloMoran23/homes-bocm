from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://concellodapontenova.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><span>{title}</span></td>
    <td class="class_folderCode"><span>12/2026</span></td>
    <td class="class_folderName"><span>Procedemento Xenérico</span></td>
    <td class="class_boardCategory"><span>{category}</span></td>
    <td class="class_description"><span>Publicación municipal</span></td>
    <td class="class_dateFrom"><span>{date}</span></td>
    <td><a href="../preview-document/{doc_id}">Documento</a></td></tr>'''


class APontenovaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self) -> None:
        doc_id = "11111111-1111-4111-8111-111111111111"
        page = row(doc_id, "Lista de contribuíntes SAF", "Anuncios", "16/11/2026")
        notices = parse_rows(page, BOARD)
        self.assertEqual(len(notices), 1)
        self.assertEqual(notices[0]["titulo"], "Lista de contribuíntes SAF")
        self.assertEqual(notices[0]["categoria"], "Anuncios")
        self.assertEqual(notices[0]["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(notices[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(
            notices[0]["url"],
            "https://concellodapontenova.sedelectronica.es/preview-document/" + doc_id,
        )

    def test_reader_follows_more_pages_and_deduplicates(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = ("<table>" + row(first_id, "Bando", "Anuncios", "01/12/2026") +
                 "</table><div class=\"more_results\" id=\"pager\"><button "
                 "onclick=\"wicketAjaxGet('../?page=2',null,null)\">Máis</button></div>")
        second = "<table>" + row(second_id, "Pleno", "Órganos de goberno", "02/12/2026") + "</table>"
        requested: list[str] = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([notice["titulo"] for notice in result.anuncios], ["Bando", "Pleno"])


if __name__ == "__main__":
    unittest.main()
