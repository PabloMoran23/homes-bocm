"""Deterministic contract tests for Benassal's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://benassal.sedelectronica.es/board/"


def row(doc_id: str, title: str, case: str, category: str, procedure: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">{case}</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title}.</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class BenassalBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_official_link(self):
        html = row(
            "2caeda37-8dd2-44fd-9bbc-092c488c8b02",
            "Edicto inicio exp. notarial de dominio para inmatriculación de finca",
            "627/2026",
            "Anuncios",
            "Certificados o Informes",
            "27/11/2026",
        )
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertTrue(record["id"].startswith("gestiona-"))
        self.assertEqual(record["url"], "https://benassal.sedelectronica.es/preview-document/2caeda37-8dd2-44fd-9bbc-092c488c8b02")
        self.assertEqual(record["fecha_publicacion"], "2026-11-27")
        self.assertEqual(record["expediente"], "627/2026")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["procedimiento"], "Certificados o Informes")

    def test_shared_reader_follows_additional_page(self):
        first = row("11111111-1111-4111-8111-111111111111", "Aviso vecinal", "1/2026", "Anuncios", "Avisos", "01/12/2026")
        second = row("22222222-2222-4222-8222-222222222222", "Edicto de exposición pública", "2/2026", "Anuncios", "Anuncios", "02/12/2026")
        page1 = f'<table>{first}</table><a class="more_results" onclick="wicketAjaxGet(\'/next-page\',null)">Mostrar más</a>'
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else f'<table>{second}</table>'

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Aviso vecinal", "Edicto de exposición pública"])


if __name__ == "__main__":
    unittest.main()
