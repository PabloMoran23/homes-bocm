from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.sant_cebria_de_vallalta import SantCebriaDeVallaltaAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://santcebriadevallalta.eadministracio.cat/board/"


def _row(doc_id: str, title: str, category: str, description: str, published: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="https://santcebriadevallalta.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-2026/12</td>
      <td class="class_folderName">Convocatòria pública</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{published}</td>
    </tr>"""


class SantCebriaBoardTests(unittest.TestCase):
    def test_adapter_uses_shared_board_reader(self):
        adapter = SantCebriaDeVallaltaAdapter("sant-cebria-de-vallalta", {})
        with patch("municipio.adapters.sant_cebria_de_vallalta.read_board") as reader:
            expected = BoardResult(BOARD, [], 0, False)
            reader.return_value = expected
            result = adapter.read_anuncios(BOARD)
        self.assertIs(result, expected)
        reader.assert_called_once_with(
            BOARD,
            user_agent="homes-municipio-sant-cebria-de-vallalta/1.0",
        )

    def test_extracts_public_pdf_attachment(self):
        page = '<iframe src="/preview/pdf/document.pdf"></iframe><a href="/preview/pdf/document.pdf">Download</a>'
        self.assertEqual(
            SantCebriaDeVallaltaAdapter.parse_attachments(page, "https://example.test/preview-document/id"),
            [{"url": "https://example.test/preview/pdf/document.pdf", "titulo": "Document PDF"}],
        )

    def test_reads_non_urbanism_notice_and_paginates(self):
        first_id = "53a16f79-6308-4180-92c8-78cb86e81173"
        second_id = "97f92009-730b-42d9-b952-3a9d331d9b12"
        first = """<table class="AdvertisementBoardListPanel"><tbody>""" + _row(
            first_id,
            "Bases de la convocatòria per a una plaça d'administratiu",
            "Ocupació pública",
            "Procés selectiu municipal",
            "02/12/2026",
        ) + """</tbody></table><div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2')">Més publicacions</button></div>"""
        second_row = _row(
            second_id,
            "Aprovació inicial del pressupost municipal",
            "Pressupost",
            "Informació pública del pressupost",
            "30/11/2026",
        )
        second = (
            "<ajax-response><component id=\"items\"><![CDATA[" + second_row +
            "]]></component><component id=\"pager\"><![CDATA["
            "<div id=\"pager\" style=\"display:none\"></div>"
            "]]></component></ajax-response>"
        )
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        employment = by_title["Bases de la convocatòria per a una plaça d'administratiu"]
        self.assertEqual(employment["categoria"], "Ocupació pública")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertTrue(employment["url"].startswith("https://"))
        self.assertEqual(
            by_title["Aprovació inicial del pressupost municipal"]["fecha_publicacion"],
            "2026-11-30",
        )


if __name__ == "__main__":
    unittest.main()
