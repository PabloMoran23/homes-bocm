from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://marmolejo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1/2026</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


def _page(row: str, *, more: bool) -> str:
    button = (
        '<div class="more_results" id="id1c"><button '
        'onclick="wicketAjaxGet(\'../?page-token=next\')">Mostrar más</button></div>'
        if more else ""
    )
    return f"<table>{row}</table>{button}"


class MarmolejoBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_second_page(self) -> None:
        first = _page(
            _row("11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo", "Empleo Público", "04/12/2026"),
            more=True,
        )
        second_row = _row(
            "22222222-2222-4222-8222-222222222222", "Aprobación ordenanza", "Normativa", "03/12/2026"
        )
        final_page = (
            "<ajax-response><component id=\"id1c\">"
            "&lt;div id=\"id1c\" style=\"display:none\"&gt;&lt;/div&gt;"
            "</component><component id=\"rows\"><![CDATA["
            + f"<table>{second_row}</table>"
            + "]]></component></ajax-response>"
        )
        requests: list[str] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else final_page

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["categoria"] == "Empleo Público")
        self.assertEqual(employment["titulo"], "Bases bolsa de empleo")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-04")
        self.assertTrue(employment["url"].startswith("https://marmolejo.sedelectronica.es/preview-document/"))
        self.assertEqual(employment["procedimiento"], "Procedimiento municipal")
        self.assertEqual(employment["expediente"], "EXP-1/2026")


if __name__ == "__main__":
    unittest.main()
