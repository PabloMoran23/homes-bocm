"""Deterministic checks for La Malahá's Gestiona notice capture configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.la_malaha import parse_pgou
from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_manifest, load_yaml


BOARD = "https://lamalaha.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{document_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">General</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Publicación municipal</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class LaMalahaTests(unittest.TestCase):
    def test_manifest_uses_official_board_and_keeps_scope_wide_capture(self):
        manifest = load_manifest("la-malaha")
        self.assertEqual(manifest.portal.base_url, "https://lamalaha.sedelectronica.es")
        self.assertEqual(manifest.provincia, "Granada")
        raw = load_yaml(manifest.path)
        self.assertEqual(raw["codigo_ine"], "18126")
        self.assertEqual(raw["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertTrue(raw["proyectos"]["enabled"])
        self.assertFalse(raw["licencias"]["enabled"])
        self.assertFalse(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])

    def test_non_urbanism_notice_preserves_source_fields(self):
        doc = "7e7c48d2-44c4-4de7-91ab-6d36f19da1f5"
        page = _row(doc, "EdictoIntencionVotoExtranjeros", "Anuncios", "01/12/2026")
        [notice] = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "EdictoIntencionVotoExtranjeros")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notice["documento_id"], doc)
        self.assertEqual(notice["url"], f"https://lamalaha.sedelectronica.es/preview-document/{doc}")
        self.assertEqual(notice["procedimiento"], "General")
        self.assertEqual(notice["expediente"], "EXP/1")

    def test_shared_reader_collects_multiple_pages_without_filtering(self):
        first_id = "7e7c48d2-44c4-4de7-91ab-6d36f19da1f5"
        second_id = "f896f9ef-79d8-4910-a022-e363b1485edf"
        first = (
            '<table>' + _row(first_id, "Edicto electoral", "Anuncios", "01/12/2026")
            + '''</table><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        )
        second = '<table>' + _row(second_id, "Cargo de agua", "Bandos", "03/12/2026") + '</table>'
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Bandos"})
        self.assertFalse(result.truncated)

    def test_pgou_inventory_links_all_four_documents_without_dates(self):
        html = """<main><h1>PGOU</h1><h2>PGOU 2019</h2>
        <a href="/wp-content/uploads/2024/02/a.pdf">Anexo a la memoria informativa</a>
        <a href="/wp-content/uploads/2024/02/b.pdf">Memoria general</a>
        <a href="/wp-content/uploads/2024/02/c.pdf">Normativa urbanística Tomo I</a>
        <a href="/wp-content/uploads/2024/02/d.pdf">Normativa urbanística Tomo II</a>
        </main>"""
        [plan] = parse_pgou(html)
        self.assertEqual(plan["titulo"], "PGOU 2019 de La Malahá")
        self.assertIsNone(plan["fecha_publicacion"])
        self.assertEqual(len(plan["documentos"]), 4)
        self.assertTrue(all(item["url"].startswith("https://www.lamalaha.com/") for item in plan["documentos"]))


if __name__ == "__main__":
    unittest.main()
