"""Parser and pagination tests for Albalate de Zorita's Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.albalate_de_zorita import AlbalateDeZoritaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">{category}</td><td class="class_description">{title}</td>
<td class="class_dateFrom">{date}</td><td class="class_dateTo"></td>
<td><a href="/preview-document/{doc_id}">Ver</a></td></tr>'''


class AlbalateDeZoritaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(
            _row("11111111-1111-4111-8111-111111111111", "Candidatos a jurado", "14/02/2025", "Anuncios"),
            "https://albalatedezorita.sedelectronica.es/board/",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Candidatos a jurado")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-14")
        self.assertEqual(rows[0]["url"], "https://albalatedezorita.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_shared_reader_follows_show_more_and_returns_union(self):
        first = '''<table><tbody>''' + _row(
            "11111111-1111-4111-8111-111111111111", "Candidatos a jurado", "14/02/2025"
        ) + '''</tbody></table><a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = '<ajax-response>' + _row(
            "22222222-2222-4222-8222-222222222222", "Información de cánones", "28/08/2026"
        ) + '</ajax-response>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        adapter = AlbalateDeZoritaAyuntamientoAdapter("albalate-de-zorita", {"request_delay_s": 0})
        result = read_board(
            "https://albalatedezorita.sedelectronica.es/board/",
            fetch=fake_fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [
            "https://albalatedezorita.sedelectronica.es/board/",
            "https://albalatedezorita.sedelectronica.es/next-page",
        ])
        self.assertEqual(adapter.slug, "albalate-de-zorita")


if __name__ == "__main__":
    unittest.main()
