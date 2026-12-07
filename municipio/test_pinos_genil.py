"""Deterministic tests for Pinos Genil's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://pinosgenil.sedelectronica.es/board/"


def row(doc_id: str, title: str, description: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">EXP-1</td>'
        + '<td class="class_folderName">Procedimiento Genérico</td>'
        + '<td class="class_boardCategory">Anuncios</td>'
        + '<td class="class_description">' + description + '</td>'
        + '<td class="class_dateFrom">' + date + '</td></tr>'
    )


class PinosGenilNoticeTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self):
        html = '<table>' + row(
            "12f86f14-0fa3-4df5-bc73-ea2fc80e1a04",
            "157-PINOS GENIL",
            "CIFRAS DE ELECTORES CENSO ELECTORAL DE PINOS GENIL",
            "06/11/2026",
        ) + "</table>"
        notices = parse_rows(html, BOARD)
        self.assertEqual(len(notices), 1)
        notice = notices[0]
        self.assertEqual(notice["titulo"], "157-PINOS GENIL")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-06")
        self.assertEqual(notice["url"], "https://pinosgenil.sedelectronica.es/preview-document/12f86f14-0fa3-4df5-bc73-ea2fc80e1a04")

    def test_follows_all_pages_until_wicket_hides_pager(self):
        first_row = row("12f86f14-0fa3-4df5-bc73-ea2fc80e1a04", "Aviso censo", "Censo", "06/11/2026")
        second_row = row("6e938bf1-4098-4cb2-8964-835d67171611", "Guía inundaciones", "Guía", "19/10/2026")
        first = (
            '<table class="AdvertisementBoardListPanel">' + first_row + '</table>'
            "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next',null)\" id=\"pager\">Mostrar más</a>"
        )
        second = (
            '<ajax-response><component id="rows">' + second_row.replace("&", "&amp;")
            + '</component><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            + '</component></ajax-response>'
        )
        fetched: list[str] = []

        def fake_fetch(request: Request) -> str:
            fetched.append(request.full_url)
            return first if len(fetched) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(fetched, [BOARD, "https://pinosgenil.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
