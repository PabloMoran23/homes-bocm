"""Deterministic tests for Loriguilla's planning and notice parsing."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.loriguilla import parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


def _row(document_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
    <td class="class_boardCategory">{category}</td><td class="class_folderCode">99/2026</td></tr>'''


class LoriguillaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Ayuda de material escolar", "Ayudas y Subvenciones")
        rows = parse_rows(page, "https://loriguilla.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Ayuda de material escolar")
        self.assertEqual(rows[0]["categoria"], "Ayudas y Subvenciones")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_shared_reader_visits_multiple_pages(self):
        first = (_row("11111111-1111-4111-8111-111111111111", "Bando de fiestas") +
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/page-two\')">Más</a>')
        second = _row("22222222-2222-4222-8222-222222222222", "Subvención cultural", "Ayudas y Subvenciones")
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://loriguilla.sedelectronica.es/board/", delay_s=0, fetch=fetch)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando de fiestas", "Subvención cultural"})


class LoriguillaPlanningTests(unittest.TestCase):
    def test_inventory_collects_all_official_documents_without_inventing_dates(self):
        page = '''<h1>Texto Consolidado Planeamiento</h1>
        <a href="/sites/default/files/media/document/pgou.pdf">Texto consolidado PGOU</a>
        <a href="/sites/default/files/media/document/plano-i01.pdf">I01 instrumentos de planeamiento</a>
        <a href="https://example.org/other.pdf">Unrelated</a>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(rows[0]["documentos"]), 2)
        self.assertTrue(rows[0]["id"].startswith("loriguilla-plan-"))
        self.assertNotIn("fecha", rows[0])
        self.assertFalse(rows[0]["publication_ready"])

    def test_missing_inventory_fails_closed(self):
        with self.assertRaises(ValueError):
            parse_planning_inventory("<html><body>No documents</body></html>")


if __name__ == "__main__":
    unittest.main()
