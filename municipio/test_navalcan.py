"""Deterministic parser and paging coverage for Navalcán's Gestiona board."""

from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.navalcan import read_bandomovil_archive
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://navalcan.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EX-1/2026</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class NavalcanBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_source_metadata(self) -> None:
        html = _row(
            "253ba5d1-7aab-4cc5-ba8e-52c6bbbd3570",
            "LISTA DEFINITIVA CANDIDATASO A JURADO HASTA 31-12-2026",
            "Anuncios",
            "13/01/2025",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-01-13")
        self.assertEqual(rows[0]["expediente"], "EX-1/2026")
        self.assertEqual(
            rows[0]["url"],
            "https://navalcan.sedelectronica.es/preview-document/253ba5d1-7aab-4cc5-ba8e-52c6bbbd3570",
        )

    def test_reads_all_rows_across_wicket_pages(self) -> None:
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria", "Empleo", "01/02/2026")
            + '</table><div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más publicaciones</a></div>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA['
            + _row("00000000-0000-0000-0000-000000000002", "Acta de pleno", "Órganos de gobierno", "02/02/2026")
            + '</table>]]></component></ajax-response>'
        )
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatoria", "Acta de pleno"})

    def test_reads_paginated_bandomovil_archive(self) -> None:
        page1 = '''<ul class="post-list"><li><a href="/navalcan/1001/0">
          <div class="post-category"><h3>Bando de empleo público</h3></div>
          <div class="post-publication">05-Diciembre-2026 09:00</div>
          <span class="badge">Info General</span><div class="comunicadobody">Bases del proceso.</div>
        </a></li></ul><a class="numerador" onclick="window.location.href='/web.php?municipio=navalcan&amp;pag=2'">2</a>'''
        page2 = '''<ul class="post-list"><li><a href="/navalcan/1002/0">
          <div class="post-category"><h3>Aviso de corte de agua</h3></div>
          <div class="post-publication">Publicado ayer a las 10:00</div>
          <span class="badge">Info General</span><div class="comunicadobody">Aviso vecinal.</div>
        </a></li></ul>'''
        requested: list[str] = []

        def fetch(url: str) -> str:
            requested.append(url)
            return page1 if "pag=" not in url else page2

        result = read_bandomovil_archive(fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        dated = next(row for row in result.anuncios if row["documento_id"] == "1001")
        relative = next(row for row in result.anuncios if row["documento_id"] == "1002")
        self.assertEqual(dated["fecha_publicacion"], "2026-12-05")
        self.assertIsNone(relative["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
