"""Deterministic tests for Arquillos' shared Gestiona notice reader."""
from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.arquillos import ArquillosAyuntamientoAdapter


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">12/2026</td>
      <td class="class_folderName">Anuncios</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ArquillosBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_second_page(self):
        ids = (
            "11111111-1111-4111-8111-111111111111",
            "22222222-2222-4222-8222-222222222222",
        )
        first = f'''
        <table><tbody>{_row(ids[0], "Corte de agua", "Avisos", "01/12/2026")}</tbody></table>
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2')">Mostrar más</button></div>
        '''
        second = f'''<ajax-response>
          <component id="results"><![CDATA[{_row(ids[1], "Aprobación de presupuesto", "Presupuesto", "02/12/2026")}]]></component>
          <component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>
        </ajax-response>'''
        pages = [first, second]
        requests: list[urllib.request.Request] = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request)
            return pages.pop(0)

        # Inject the deterministic transport into the shared reader used by this adapter.
        from municipio.gestiona_board import read_board

        with patch(
            "municipio.adapters.arquillos.read_board",
            side_effect=lambda url: read_board(url, fetch=fetch, sleep=lambda _: None),
        ):
            result = ArquillosAyuntamientoAdapter("arquillos").read_anuncios(
                "https://arquillos.sedelectronica.es/board/"
            )

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Corte de agua", "Aprobación de presupuesto"
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Avisos")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-02")


if __name__ == "__main__":
    unittest.main()
