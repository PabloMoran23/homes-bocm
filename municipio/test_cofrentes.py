"""Deterministic tests for Cofrentes' shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.cofrentes import CofrentesAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Órganos de gobierno") -> str:
    return f'''<tr><td class="class_name">{title}</td><td><a href="/preview-document/{doc_id}">ver</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Administración</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/02/2026</td></tr>'''


class CofrentesAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        row = parse_rows(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo"),
                         "https://cofrentes.sedelectronica.es/board/")[0]
        self.assertEqual(row["titulo"], "Convocatoria de empleo")
        self.assertEqual(row["categoria"], "Órganos de gobierno")
        self.assertEqual(row["fecha_publicacion"], "2026-02-01")
        self.assertTrue(row["url"].startswith("https://cofrentes.sedelectronica.es/"))

    def test_shared_reader_follows_multiple_pages(self):
        first_url = "https://cofrentes.sedelectronica.es/board/"
        more_url = "https://cofrentes.sedelectronica.es/next"
        doc1, doc2 = "00000000-0000-0000-0000-000000000001", "00000000-0000-0000-0000-000000000002"
        first = ("<table id='rows'>" + _row(doc1, "Convocatoria") + "</table>"
                 f'<a class="more_results" id="more" href="{more_url}" onclick="wicketAjaxGet(\'{more_url}\')">Más</a>')
        second = "<ajax-response>" + _row(doc1, "Convocatoria") + _row(doc2, "Presupuesto") + "</ajax-response>"

        def fetch(request):
            return first if request.full_url == first_url else second

        adapter = CofrentesAyuntamientoAdapter("cofrentes", {"request_delay_s": 0})
        with patch("municipio.adapters.cofrentes.read_board",
                   side_effect=lambda url, **kwargs: read_board(url, fetch=fetch, sleep=lambda _: None, **kwargs)):
            result = adapter.read_anuncios(first_url)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
