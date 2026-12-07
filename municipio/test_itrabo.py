"""Deterministic tests for the Ítrabo Gestiona notice board adapter."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, desc: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">{desc}</td>
<td class="class_dateFrom">07/12/2026</td><td><a href="/preview-document/{doc_id}">Ver</a></td></tr>'''


class ItraboAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice(self):
        page = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Selección de socorrista")
        # Exercise the shared Gestiona row parser through its public reader.
        from municipio.gestiona_board import parse_rows
        records = parse_rows(page, "https://itrabo.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(records[0]["descripcion"], "Selección de socorrista")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-07")
        self.assertTrue(records[0]["id"].startswith("gestiona-"))

    def test_reads_multiple_pages(self):
        first = ("<table>" + row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Uno")
                 + "</table><a class=\"more_results\" href=\"/ajax-next\" onclick=\"wicketAjaxGet('/ajax-next')\">Más</a>")
        second = "<table>" + row("22222222-2222-4222-8222-222222222222", "Proceso selectivo", "Dos") + "</table>"
        def fetch(request: urllib.request.Request) -> str:
            return first if request.full_url.endswith("/board/") else second
        result = read_board("https://itrabo.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Aviso municipal", "Proceso selectivo"})


if __name__ == "__main__":
    unittest.main()
