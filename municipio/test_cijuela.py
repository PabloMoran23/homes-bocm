"""Deterministic tests for Cijuela's official Gestiona notice board."""

from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://cijuela.sedelectronica.es/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-{document_id[:4]}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _board(rows: str, more: str = "") -> str:
    return f'<table>{rows}</table>{more}'


class CijuelaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self) -> None:
        html = _board(
            _row("11111111-1111-4111-8111-111111111111", "Bases selección", "Empleo Público", "15/01/2026")
        )
        records = parse_rows(html, "https://cijuela.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Empleo Público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-01-15")
        self.assertEqual(records[0]["titulo"], "Bases selección")
        self.assertEqual(records[0]["url"], "https://cijuela.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_collects_rows_across_show_more_pages(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first_more = '''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('/next')">Mostrar más</button></div>'''
        first = _board(_row(first_id, "Bases selección", "Empleo Público", "15/01/2026"), first_more)
        second_fragment = _row(second_id, "Convocatoria de pleno", "Anuncios", "02/12/2026")
        final = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div class="more_results" id="pager" style="display:none"></div>'
            ']]></component><component id="results"><![CDATA['
            + second_fragment
            + ']]></component></ajax-response>'
        )

        responses = iter((first, final))
        requested: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(
            "https://cijuela.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bases selección", "Convocatoria de pleno"})
        self.assertEqual(len(requested), 2)


if __name__ == "__main__":
    unittest.main()
