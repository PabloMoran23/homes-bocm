"""Deterministic tests for Tiana's shared Gestiona notice-board capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.tiana import PLANNING_LISTS, parse_planning_text


BOARD = "https://tiana.eadministracio.cat/board/"


def _row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="https://tiana.eadministracio.cat/preview-document/{doc_id}"
      title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-2026/1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}</td>
      <td class="class_dateFrom">{date}</td></tr>'''


class TianaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = _row(
            "8c2c4347-3319-4cec-a7fa-306e33063df4",
            "Convocatòria de plaça administrativa",
            "Seleccions de Personal",
            "Anuncis",
            "03/02/2026",
        )
        [notice] = parse_rows(html, BOARD)
        self.assertEqual(notice["titulo"], "Convocatòria de plaça administrativa")
        self.assertEqual(notice["procedimiento"], "Seleccions de Personal")
        self.assertEqual(notice["categoria"], "Anuncis")
        self.assertEqual(notice["fecha_publicacion"], "2026-02-03")
        self.assertEqual(notice["url"], "https://tiana.eadministracio.cat/preview-document/8c2c4347-3319-4cec-a7fa-306e33063df4")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_follows_more_button_across_pages(self):
        first_row = _row(
            "8c2c4347-3319-4cec-a7fa-306e33063df4", "Anunci de personal",
            "Seleccions de Personal", "Anuncis", "03/02/2026",
        )
        second_row = _row(
            "ea2232d1-ae47-45ec-a534-daf3648bba66", "Edicte d'ordenança",
            "Aprovació d'Ordenança", "Edictes", "02/02/2026",
        )
        first = f'''<table>{first_row}</table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('?cursor=page2')">Veure'n més</button></div>'''
        final = f'''<ajax-response><component id="table"><![CDATA[{second_row}]]></component>
        <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>'''
        requests = []

        def fetch(request):
            requests.append(request)
            return first if len(requests) == 1 else final

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Anunci de personal", "Edicte d'ordenança"})
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)

    def test_planning_inventory_parses_explicit_metadata_and_skips_historic(self):
        text = """
        2022/078631       271     PE INTEGRAL D'AMPLIACIÓ D'ÚS AMB OBRES A LA FINCA DE CAN FÀBREGAS   V   31/10/2024                  27/11/2024
                          AMB UNA SEGONA PART DEL TÍTOL
        1953/000011       002     PLA COMARCAL HISTÒRIC                                              H   03/12/1953
        """
        rows = parse_planning_text(text, PLANNING_LISTS["b"], source_kind="b")
        self.assertEqual(len(rows), 1)
        record = rows[0]
        self.assertEqual(record["expediente"], "2022/078631")
        self.assertIn("AMB UNA SEGONA PART DEL TÍTOL", record["titulo"])
        self.assertEqual(record["fecha_aprob"], "2024-10-31")
        self.assertEqual(record["fecha_publicacion"], "2024-11-27")
        self.assertEqual(record["url"], PLANNING_LISTS["b"])


if __name__ == "__main__":
    unittest.main()
