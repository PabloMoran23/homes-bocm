from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://maella.sedelectronica.es/board/"


def _row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://maella.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción oficial</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class MaellaGestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self) -> None:
        employment_id = "00000000-0000-0000-0000-000000000001"
        aid_id = "00000000-0000-0000-0000-000000000002"
        first = f'''<table><tbody>{_row(employment_id, "Bolsa de empleo de socorrista", "Recursos Humanos", "Empleo", "06/12/2026")}</tbody></table>
          <div id="pager"><a class="more_results" onclick="wicketAjaxGet('/page-2',null)">Mostrar más</a></div>'''
        second = f'''<ajax-response><component id="items"><![CDATA[{_row(aid_id, "Ayuda para el deporte local", "Subvenciones", "Ayudas", "05/12/2026")}]]></component></ajax-response>'''
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertIn("Bolsa de empleo de socorrista", by_title)
        self.assertEqual(by_title["Bolsa de empleo de socorrista"]["categoria"], "Empleo")
        self.assertEqual(by_title["Bolsa de empleo de socorrista"]["fecha_publicacion"], "2026-12-06")
        self.assertIn("Ayuda para el deporte local", by_title)
        self.assertEqual(by_title["Ayuda para el deporte local"]["procedimiento"], "Subvenciones")


if __name__ == "__main__":
    unittest.main()
