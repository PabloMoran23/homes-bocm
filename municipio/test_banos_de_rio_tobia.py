from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


BOARD = "https://ayunbrt.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str, description: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode"><span>EXP/2026</span></td>
      <td class="class_folderName"><span>{procedure}</span></td>
      <td class="class_boardCategory"><span>Anuncios</span></td>
      <td class="class_description"><span>{description}</span></td>
      <td class="class_dateFrom"><span>{date}</span></td>
    </tr>'''


def page(rows: str, next_url: str | None = None) -> str:
    more = (
        f'<a id="pager" class="more_results" onclick="wicketAjaxGet(\'{next_url}\')">Más</a>'
        if next_url else ""
    )
    return f'<table>{rows}</table>{more}'


class BanosDeRioTobiaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_source_metadata(self) -> None:
        html = page(row(
            "569aa124-e3b5-4ece-86e6-b69fa3112bb1",
            "Anuncio de cobranza",
            "Padrón Fiscal",
            "Cobranza de cuota general",
            "26/11/2026",
        ))
        result = read_board(
            BOARD,
            delay_s=0,
            fetch=lambda request: html,
            sleep=lambda _: None,
        )
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Anuncio de cobranza")
        self.assertEqual(notice["procedimiento"], "Padrón Fiscal")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-26")
        self.assertEqual(notice["url"], "https://ayunbrt.sedelectronica.es/preview-document/569aa124-e3b5-4ece-86e6-b69fa3112bb1")

    def test_follows_all_exposed_pages_until_wicket_hides_more_control(self) -> None:
        first = page(
            row("11111111-1111-4111-8111-111111111111", "Aviso uno", "Proc. A", "Descripción A", "01/12/2026"),
            "/next1",
        )
        second = page(
            row("22222222-2222-4222-8222-222222222222", "Aviso dos", "Proc. B", "Descripción B", "02/12/2026"),
            "/next2",
        )
        final = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        responses = {BOARD: first, "https://ayunbrt.sedelectronica.es/next1": second,
                     "https://ayunbrt.sedelectronica.es/next2": final}
        visited: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return responses[request.full_url]

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso uno", "Aviso dos"])
        self.assertEqual(len(visited), 3)


if __name__ == "__main__":
    unittest.main()
