"""Deterministic tests for the Madrigal Gestiona notice board adapter."""

from __future__ import annotations

import unittest

from municipio.adapters.madrigal_de_las_altas_torres import MadrigalDeLasAltasTorresAdapter
from municipio.gestiona_board import read_board


BOARD = "https://aytomadrigaldelasaltastorres.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://aytomadrigaldelasaltastorres.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-{doc_id[:4]}</td>
      <td class="class_folderName">Procedimiento municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class MadrigalAdapterTests(unittest.TestCase):
    def test_adapter_reads_notice_board(self) -> None:
        adapter = MadrigalDeLasAltasTorresAdapter(
            slug="madrigal-de-las-altas-torres", config={"request_delay_s": 0}
        )
        self.assertEqual(adapter.slug, "madrigal-de-las-altas-torres")
        self.assertTrue(callable(adapter.read_anuncios))

    def test_non_urbanism_notice_is_preserved(self) -> None:
        page = "<table>" + _row(
            "4faba03f-0e91-42bc-855e-0bba36b3dcfb",
            "ANUNCIO VACANTE JUEZ DE PAZ SUSTITUTO",
            "Anuncios",
            "11/11/2026",
        ) + "</table>"
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "ANUNCIO VACANTE JUEZ DE PAZ SUSTITUTO")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-11")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_all_pages_are_followed_and_union_is_returned(self) -> None:
        first = """<table>ROW1</table><div class="more_results" id="pager"><a onclick="wicketAjaxGet('../?page=2')">Más</a></div>""".replace(
            "ROW1",
            _row("4faba03f-0e91-42bc-855e-0bba36b3dcfb", "Vacante juez de paz", "Anuncios", "11/11/2026"),
        )
        second = "<table>" + _row(
            "5e98cfbb-2e66-43db-97ef-f7c6a7bafe82",
            "Ordenanza del registro electrónico",
            "Ordenanzas y reglamentos",
            "14/12/2010",
        ) + "</table>"
        calls: list[str] = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["fecha_publicacion"] for notice in result.anuncios},
            {"2026-11-11", "2010-12-14"},
        )


if __name__ == "__main__":
    unittest.main()
