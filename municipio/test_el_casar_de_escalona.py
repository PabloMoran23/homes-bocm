"""Deterministic tests for El Casar de Escalona's Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://elcasardeescalona.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">1/2026</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ElCasarDeEscalonaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        doc_id = "c9a00642-af5b-45a2-8d01-4ca6dd8cac9b"
        html = row(doc_id, "Censo Residentes Elecciones Municipales 2027", "Elecciones", "Anuncios", "02/12/2026")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Censo Residentes Elecciones Municipales 2027")
        self.assertEqual(records[0]["procedimiento"], "Elecciones")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(records[0]["url"], BOARD.replace("/board/", f"/preview-document/{doc_id}"))

    def test_reader_follows_additional_board_page(self):
        first_id = "c9a00642-af5b-45a2-8d01-4ca6dd8cac9b"
        second_id = "c05024ce-97d0-416d-82a7-6b5434693a85"
        first = row(first_id, "Censo Residentes Elecciones Municipales 2027", "Elecciones", "Anuncios", "02/12/2026")
        first += '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'/more\')">Mostrar más</a>'
        second = row(second_id, "Información Pública de Cánones", "Procedimiento Genérico", "Anuncios", "07/09/2026")

        def fake_fetch(request: Request) -> str:
            if request.full_url == BOARD:
                return first
            self.assertEqual(request.full_url, "https://elcasardeescalona.sedelectronica.es/more")
            self.assertEqual(request.get_header("Wicket-ajax"), "true")
            return f'<ajax-response><component id="pager">{second}</component></ajax-response>'

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
