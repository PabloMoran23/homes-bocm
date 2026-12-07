"""Deterministic tests for Valderrobres' official Gestiona notice board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.valderrobres import ValderrobresAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str = "05/11/2026") -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://valderrobres.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EX-1/2026</td>
      <td class="class_folderName">Procedimiento de prueba</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class ValderrobresBoardTests(unittest.TestCase):
    board_url = "https://valderrobres.sedelectronica.es/board/"

    def test_non_urbanism_notice_is_preserved_with_source_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "Aprobación de ordenanza fiscal",
            "Ordenanzas y reglamentos",
        )
        records = parse_rows(page, self.board_url)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "Aprobación de ordenanza fiscal")
        self.assertEqual(notice["categoria"], "Ordenanzas y reglamentos")
        self.assertEqual(notice["procedimiento"], "Procedimiento de prueba")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-05")
        self.assertEqual(notice["expediente"], "EX-1/2026")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_shared_reader_visits_next_page_and_deduplicates_union(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first_page = f'''<table><tbody>{_row(first_id, "Bando de fiestas", "Bandos")}
          </tbody></table><a class="more_results" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second_page = (
            '<ajax-response><component id="id11">'
            + _row(second_id, "Aprobación de ordenanza fiscal", "Ordenanzas y reglamentos")
            + "</component></ajax-response>"
        )
        requests: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first_page if len(requests) == 1 else second_page

        result = read_board(self.board_url, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("Bando de fiestas", {row["titulo"] for row in result.anuncios})
        self.assertIn("Aprobación de ordenanza fiscal", {row["titulo"] for row in result.anuncios})
        self.assertEqual(requests, [self.board_url, "https://valderrobres.sedelectronica.es/next-page"])

    def test_adapter_uses_shared_gestiona_board_reader(self):
        adapter = ValderrobresAyuntamientoAdapter(
            slug="valderrobres", base_url="https://valderrobres.sedelectronica.es"
        )
        self.assertEqual(adapter.slug, "valderrobres")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
