"""Deterministic tests for the San Andrés y Sauces notice reader."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.san_andres_y_sauces import SanAndresYSaucesAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="https://sanandresysauces.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-2026/1</td>
      <td class="class_folderName">Otros</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción oficial</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(row: str, more: bool) -> str:
    button = (
        '<div class="more_results" id="id26"><button '
        'onclick="wicketAjaxGet(\'../?x=next\')">Mostrar más</button></div>'
        if more else ""
    )
    return f'<table>{row}</table>{button}'


class SanAndresYSaucesNoticeTests(unittest.TestCase):
    def test_adapter_uses_shared_gestiona_reader(self):
        adapter = SanAndresYSaucesAdapter()
        self.assertEqual(adapter.read_anuncios.__func__, SanAndresYSaucesAdapter.read_anuncios)

    def test_non_urbanism_notice_is_preserved(self):
        html = _page(
            _row("151f26f6-2310-4371-832f-8a582e94c1e2", "Convocatoria de sesión ordinaria", "Organización y funcionamiento", "03/12/2026"),
            False,
        )
        from municipio.gestiona_board import parse_rows

        records = parse_rows(html, "https://sanandresysauces.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de sesión ordinaria")
        self.assertEqual(records[0]["categoria"], "Organización y funcionamiento")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-03")

    def test_reader_follows_more_results_and_deduplicates(self):
        first = _page(
            _row("151f26f6-2310-4371-832f-8a582e94c1e2", "Convocatoria", "Órganos de gobierno", "03/12/2026"),
            True,
        )
        second = _page(
            _row("151f26f6-2310-4371-832f-8a582e94c1e2", "Convocatoria", "Órganos de gobierno", "03/12/2026")
            + _row("7a1a0aa7-0500-40d1-84cc-05fc4fa60354", "Aprobación inicial del presupuesto", "Hacienda", "02/12/2026"),
            False,
        )
        responses = iter([first, second])
        requests_seen: list[urllib.request.Request] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests_seen.append(request)
            return next(responses)

        result = read_board(
            "https://sanandresysauces.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(requests_seen[1].get_header("Wicket-ajax"), "true")


if __name__ == "__main__":
    unittest.main()
