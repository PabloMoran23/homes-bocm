"""Deterministic tests for Foios's all-notices Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id: str, title: str, date: str, category: str) -> str:
    return f'''<tr class="class_name">
      <td class="class_name">{title}</td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Disposicions Normatives</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Full source description</td>
      <td class="class_dateFrom">{date}</td>
      <td><a href="/preview-document/{doc_id}">Document</a></td>
    </tr>'''


class FoiosBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_metadata(self):
        html = row("11111111-1111-1111-1111-111111111111", "Aviso de padrón", "03/11/2026", "Anuncis")
        records = parse_rows(html, "https://foios.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Aviso de padrón")
        self.assertEqual(record["categoria"], "Anuncis")
        self.assertEqual(record["procedimiento"], "Disposicions Normatives")
        self.assertEqual(record["fecha_publicacion"], "2026-11-03")
        self.assertEqual(record["url"], "https://foios.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reader_follows_all_wicket_pages(self):
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        first = f'''<table>{row(first_id, "Aviso de padrón", "03/11/2026", "Anuncis")}</table>
          <div id="pager"><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = f'''<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>
          <table>{row(second_id, "Normativa de planeamiento", "04/11/2026", "Ordenances i reglaments")}</table>]]></component></ajax-response>'''
        requested: list[str] = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board("https://foios.sedelectronica.es/board/", delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, ["https://foios.sedelectronica.es/board/", "https://foios.sedelectronica.es/next"])
        self.assertEqual({item["categoria"] for item in result.anuncios}, {"Anuncis", "Ordenances i reglaments"})


if __name__ == "__main__":
    unittest.main()
