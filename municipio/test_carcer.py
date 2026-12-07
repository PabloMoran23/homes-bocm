"""Deterministic tests for Càrcer's Gestiona notice capture contract."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://carcer.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">12/2026</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Descripción pública</td>
    <td class="class_dateFrom">02/12/2026</td></tr>'''


class CarcerBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_metadata(self):
        source = row("11111111-1111-1111-1111-111111111111",
                     "Convocatoria de empleo temporal",
                     "Seleccions de Personal i Provisions de Llocs de treball")
        parsed = parse_rows(source, BOARD)
        self.assertEqual(len(parsed), 1)
        notice = parsed[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo temporal")
        self.assertEqual(notice["procedimiento"], "Seleccions de Personal i Provisions de Llocs de treball")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["url"], "https://carcer.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reads_all_pages_when_more_results_are_exposed(self):
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        first = (row(first_id, "Bando de información municipal", "Avisos") +
                 '''<a class="more_results" onclick="wicketAjaxGet('/next', null)">Mostrar más</a>''')
        second = row(second_id, "Convocatoria de empleo temporal", "Seleccions de Personal")
        requests_seen: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests_seen.append(request)
            return first if len(requests_seen) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {first_id, second_id})
        self.assertEqual(requests_seen[1].get_header("Wicket-ajax"), "true")


if __name__ == "__main__":
    unittest.main()
