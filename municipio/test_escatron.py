"""Deterministic tests for Escatrón's official Gestiona notice board."""

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://escatron.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://escatron.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
<td class="class_folderCode">EXP-1/2026</td><td class="class_folderName">Procedimiento genérico</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Descripción oficial</td>
<td class="class_dateFrom">{date}</td></tr>'''


class EscatronBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo",
            "03/12/2026",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["expediente"], "EXP-1/2026")
        self.assertEqual(
            rows[0]["url"],
            "https://escatron.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111",
        )

    def test_reader_collects_second_page_without_subject_filter(self):
        first = _row(
            "11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios", "03/12/2026"
        ) + '''<a class="more_results" onclick="wicketAjaxGet('../?page=2',null,null)">Mostrar más</a>'''
        second = _row(
            "22222222-2222-4222-8222-222222222222", "Contrato de obras", "Contratación", "02/12/2026"
        )
        responses = iter([first, second])
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["categoria"] for row in result.anuncios], ["Anuncios", "Contratación"])
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
