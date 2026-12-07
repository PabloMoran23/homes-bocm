from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.adapters.el_barco_de_avila import parse_planning_index
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, description: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ElBarcoDeAvilaAdapterTests(unittest.TestCase):
    def test_planning_index_requires_all_sections_and_keeps_dates_unknown(self):
        page = "DOCUMENTO NORMATIVO MP11.NUM2023 PEPCH2023 ESTUDIO DE DETALLE"
        rows = parse_planning_index(page)
        self.assertEqual(len(rows), 4)
        self.assertTrue(all(row["fecha_publicacion"] is None for row in rows))
        self.assertTrue(all(row["lat"] is None and row["geometry"] is None for row in rows))
        self.assertEqual(len({row["id"] for row in rows}), 4)
        with self.assertRaises(ValueError):
            parse_planning_index("documento normativo")

    def test_board_capture_includes_non_urbanism_notice_and_pagination(self):
        first = f'''<table class="AdvertisementBoardListPanel">
          {_row('00000000-0000-0000-0000-000000000001', 'ANUNCIO', 'Anuncios', 'APROBACIÓN BASES PARTICIPACIÓN MERCADO NAVIDEÑO', '16/11/2026')}
          <tr><td><a class="more_results" id="pager" onclick="wicketAjaxGet('/board/next',null,null)">Mostrar más</a></td></tr>
        </table>'''
        second = f'''<ajax-response>
          {_row('00000000-0000-0000-0000-000000000002', 'PUBLICACIÓN BOP', 'Presupuesto', 'MODIFICACIÓN PRESUPUESTARIA 2/2026', '17/11/2026')}
          <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>
        </ajax-response>'''
        pages = [first, second]

        def fetch(request: Request) -> str:
            self.assertIsInstance(request, Request)
            return pages.pop(0)

        result = read_board("https://elbarcodeavila.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["descripcion"], "APROBACIÓN BASES PARTICIPACIÓN MERCADO NAVIDEÑO")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(result.anuncios[1]["categoria"], "Presupuesto")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-11-17")
        self.assertEqual(len(pages), 0)


if __name__ == "__main__":
    unittest.main()
