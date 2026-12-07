"""Deterministic tests for La Pobla Tornesa's public notice capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://lapoblatornesa.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str = "26/11/2026") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://lapoblatornesa.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento público</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de prueba</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class LaPoblaTornesaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self) -> None:
        html = _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo",
            "01/02/2026",
        )
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(records[0]["categoria"], "Empleo")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-02-01")
        self.assertTrue(records[0]["url"].startswith("https://"))

    def test_wicket_pagination_collects_all_rows(self) -> None:
        first_url = "https://lapoblatornesa.sedelectronica.es/board/"
        next_endpoint = "../?x=next-page"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria", "Empleo")
            + '</table><a class="more_results" href="#" '
            + f'onclick="wicketAjaxGet(\'{next_endpoint}\',null,null,function(){{}})">Más</a>'
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación de presupuesto", "Hacienda")
            + "</table>"
        )
        responses = {first_url: first, "https://lapoblatornesa.sedelectronica.es/?x=next-page": second}
        seen: list[str] = []

        def fetch(request):
            seen.append(request.full_url)
            return responses[request.full_url]

        result = read_board(first_url, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Hacienda")
        self.assertEqual(len(seen), 2)


if __name__ == "__main__":
    unittest.main()
