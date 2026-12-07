"""Deterministic contract tests for Fuensanta de Martos' Gestiona board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://fuensantademartos.sedelectronica.es/board/"


def row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">{title}</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class FuensantaDeMartosBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_captured_with_source_metadata(self) -> None:
        doc_id = "94a73b5c-3f0b-4d2d-958d-2dce2430d706"
        page = '<table><tbody>' + row(doc_id, "Acta de selección de personal", "Empleo Público", "03/12/2026") + '</tbody></table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Acta de selección de personal")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertTrue(notice["id"].startswith("gestiona-"))
        self.assertEqual(notice["url"], f"https://fuensantademartos.sedelectronica.es/preview-document/{doc_id}")

    def test_reads_all_pages_without_dropping_non_urbanism_rows(self) -> None:
        first_id = "94a73b5c-3f0b-4d2d-958d-2dce2430d706"
        second_id = "ef31ad4a-c28c-4e77-b4e4-49fc7c0161b2"
        first = '<table><tbody>' + row(first_id, "Acta de selección", "Empleo Público", "03/12/2026") + '</tbody></table>'
        first += """<a class="more_results" onclick="wicketAjaxGet('/board/?wicket:interface=:1:board:more:link::IBehaviorListener:0:-1')">Más</a>"""
        second = '<table><tbody>' + row(second_id, "Aprobación de ordenanza", "Anuncios", "02/12/2026") + '</tbody></table>'
        responses = [first, second]
        requests: list[urllib.request.Request] = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request)
            return responses.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["documento_id"] for r in result.anuncios], [first_id, second_id])
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")


if __name__ == "__main__":
    unittest.main()
