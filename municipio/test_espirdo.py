"""Deterministic tests for Espirdo's configured public notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://espirdo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:8]}</td>
    <td class="class_folderName">Procedimiento municipal</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Aviso publicado</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class EspirdoBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self) -> None:
        first_id = "6803ee89-021d-4abc-b125-9400b0852bfd"
        second_id = "1f2de3b3-22e7-4557-8360-37f3323c5c4d"
        first_page = f'''<html><div id="board"><table>{_row(first_id, "Anuncio de la convocatoria", "Anuncios", "03/12/2026")}</table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next-page')">Mostrar más</button></div></div></html>'''
        second_page = f'''<ajax-response><component id="rows"><![CDATA[<table>{_row(second_id, "Bando sanitario", "Bandos", "05/11/2026")}</table>]]></component></ajax-response>'''
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first_page if len(requests) == 1 else second_page

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        bando = by_title["Bando sanitario"]
        self.assertEqual(bando["categoria"], "Bandos")
        self.assertEqual(bando["fecha_publicacion"], "2026-11-05")
        self.assertEqual(
            bando["url"],
            f"https://espirdo.sedelectronica.es/preview-document/{second_id}",
        )

    def test_board_identity_is_stable(self) -> None:
        doc_id = "2d9a2662-1057-4ba1-a726-9431e35dc1c8"
        page = f'''<html><table>{_row(doc_id, "Propuesta Espirdo", "Anuncios", "18/11/2026")}</table></html>'''
        read = lambda request: page
        one = read_board(BOARD, fetch=read, sleep=lambda _: None)
        two = read_board(BOARD, fetch=read, sleep=lambda _: None)
        self.assertEqual(one.anuncios[0]["id"], two.anuncios[0]["id"])


if __name__ == "__main__":
    unittest.main()
