"""Deterministic regression tests for Calaf's official feeds."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.calaf import INE, parse_planning_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, expediente: str, description: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://calaf.eadministracio.cat/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procediment Genèric</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class CalafBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notices(self):
        board = "https://calaf.eadministracio.cat/board/"
        page1 = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Anunci pressupost", "1/2026", "Exposició pública", "01/12/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar més</a>'
        )
        page2 = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("22222222-2222-4222-8222-222222222222", "Borsa de treball de vigilant", "2/2026", "Procés selectiu municipal", "02/12/2026")
            + "</table>"
        )
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else page2

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)
        employment = next(row for row in result.anuncios if "vigilant" in row["titulo"])
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["expediente"], "2/2026")
        self.assertIn("preview-document/22222222-2222-4222-8222-222222222222", employment["url"])

    def test_official_planning_link_is_scoped_to_calaf(self):
        html = '''<html><a href="http://dtes.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&amp;municipiSel=08031">Enllaç directe al POUM de Calaf</a></html>'''
        rows = parse_planning_page(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], INE)
        self.assertIn("municipiSel=08031", rows[0]["url_documento"])
        self.assertIsNone(rows[0]["fecha"])


if __name__ == "__main__":
    unittest.main()
