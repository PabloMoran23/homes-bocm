"""Deterministic contract tests for Molvízar's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, description: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Empleo público</td>
      <td class="class_boardCategory">Personal</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class MolvizarGestionaBoardTest(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self) -> None:
        page_one = f'''
          <div class="AdvertisementBoardListPanel">
            <table><tbody>{_row('00000000-0000-0000-0000-000000000001', 'Convocatoria de empleo', 'Selección de personal', '02/12/2026')}</tbody></table>
            <div class="more_results" id="pager">
              <button onclick="wicketAjaxGet('../?x=next-token')">Mostrar más</button>
            </div>
          </div>'''
        page_two = f'''
          <ajax-response>
            {_row('00000000-0000-0000-0000-000000000002', 'Aprobación de ordenanza', 'Información pública de norma municipal', '01/12/2026')}
            <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>
          </ajax-response>'''
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return page_one if len(requests) == 1 else page_two

        result = read_board(
            "https://molvizar.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["Convocatoria de empleo", "Aprobación de ordenanza"],
        )
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[0]["categoria"], "Personal")


if __name__ == "__main__":
    unittest.main()
