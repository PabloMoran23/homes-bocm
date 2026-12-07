from __future__ import annotations

import html
import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://vilafrancadebonany.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procediment municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripció de {title}</td>
      <td class="class_dateFrom">{date}</td>
      <td class="class_endDate">15/12/2026</td>
    </tr>'''


class VilafrancaGestionaTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        markup = row(
            "5748f91f-8c5b-4155-ab84-cd3385b60ed6",
            "Convocatòria Ple Ordinari",
            "Òrgans de govern",
            "03/12/2026",
        )
        found = parse_rows(markup, BOARD)
        self.assertEqual(len(found), 1)
        notice = found[0]
        self.assertEqual(notice["titulo"], "Convocatòria Ple Ordinari")
        self.assertEqual(notice["categoria"], "Òrgans de govern")
        self.assertEqual(notice["expediente"], "EXP/1")
        self.assertEqual(notice["procedimiento"], "Procediment municipal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["fecha_fin"], "2026-12-15")
        self.assertEqual(
            notice["url"],
            "https://vilafrancadebonany.sedelectronica.es/preview-document/5748f91f-8c5b-4155-ab84-cd3385b60ed6",
        )

    def test_reader_follows_next_page_and_returns_union(self):
        first = (
            '<table>'
            + row("5748f91f-8c5b-4155-ab84-cd3385b60ed6", "Convocatòria Ple", "Òrgans de govern", "03/12/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'?x=page2\',null)">Mostra més</a>'
        )
        second_row = row(
            "d7a5af9c-8aa1-421e-b0e4-e3eced9024f7",
            "Valoració provisional concurs-oposició",
            "Ocupació pública",
            "01/12/2026",
        )
        response = '<ajax-response><component id="rows">' + html.escape(second_row) + '</component></ajax-response>'
        pages = iter((first, response))
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return next(pages)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any(r["titulo"].startswith("Valoració provisional") for r in result.anuncios))
        self.assertEqual(requests, [BOARD, "https://vilafrancadebonany.sedelectronica.es/board/?x=page2"])


if __name__ == "__main__":
    unittest.main()
