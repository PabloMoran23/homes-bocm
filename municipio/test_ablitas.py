"""Deterministic Ablitas adapter and Gestiona board parser tests."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.ablitas import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(title: str, doc: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_dateFrom">24/11/2026</td>
    <td><a href="/preview-document/{doc}">Ver</a></td></tr>'''


class AblitasAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_documents_and_unknown_dates(self):
        html = '''<a href="https://ablitas.es/wp-content/uploads/planeamiento-urbanistico-municipal-ablitas.pdf">Planeamiento Urbanistico Municipal (PDF)</a>
        <a href="https://ablitas.es/wp-content/uploads/aprobacion-definitiva-pgm-ablitas.pdf">Aprobacio\u0301n Definitiva del Texto (PDF)</a>
        <a href="https://example.org/plan-general.pdf">Plan General externo</a>'''
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 2)
        by_url = {row["url_documento"]: row for row in rows}
        self.assertIn("https://ablitas.es/wp-content/uploads/planeamiento-urbanistico-municipal-ablitas.pdf", by_url)
        self.assertIn("https://ablitas.es/wp-content/uploads/aprobacion-definitiva-pgm-ablitas.pdf", by_url)
        self.assertIsNone(by_url["https://ablitas.es/wp-content/uploads/planeamiento-urbanistico-municipal-ablitas.pdf"]["fecha_publicacion"])

    def test_board_capture_includes_non_urbanism_notice_and_paginates(self):
        first = f'''<table>{_row("Aviso Impuestos 2º Sem 2026", "11111111-1111-4111-8111-111111111111")}</table>
        <a class="more_results" id="more" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = f'''<ajax-response><component id="table"><![CDATA[<table>{_row("Lista definitiva de candidatos a jurado 2025-26", "22222222-2222-4222-8222-222222222222")}</table>]]></component></ajax-response>'''
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://ablitas.sedelectronica.es/board/", delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso Impuestos 2º Sem 2026", "Lista definitiva de candidatos a jurado 2025-26"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")


if __name__ == "__main__":
    unittest.main()
