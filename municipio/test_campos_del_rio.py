from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://camposdelrio.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1/2026</td><td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


def _page(rows: str, next_url: str | None = None) -> str:
    more = (f'<div class="more_results" id="pager"><button onclick="wicketAjaxGet(\'{next_url}\')">Más</button></div>'
            if next_url else '')
    return f'<html><table class="AdvertisementBoardListPanel">{rows}</table>{more}</html>'


class CamposDelRioTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        page = _page(_row("11111111-1111-4111-8111-111111111111", "Bando de corte de agua", "Anuncios", "04/12/2026"))
        # Exercise the shared parser without network, retaining the source's
        # original category, document link and explicit publication date.
        from municipio.gestiona_board import parse_rows
        rows = parse_rows(page, "https://camposdelrio.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["url"], "https://camposdelrio.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_ajax_pages(self):
        first = _page(_row("11111111-1111-4111-8111-111111111111", "Bando municipal", "Anuncios", "04/12/2026"), "../?x=next")
        second = '<ajax-response><component id="id2"><![CDATA[' + _page(
            _row("22222222-2222-4222-8222-222222222222", "Tasa de basura", "Hacienda", "03/12/2026")
        ) + ']]></component></ajax-response>'
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://camposdelrio.sedelectronica.es/board/", fetch=fake_fetch, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Hacienda"})


if __name__ == "__main__":
    unittest.main()
