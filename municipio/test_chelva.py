"""Deterministic tests for Chelva's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
import urllib.request
from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_manifest, load_yaml


BOARD = "https://chelva.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento genérico</td>'
        '<td class="class_boardCategory">' + category + "</td>"
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + "</td>"
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class ChelvaAdapterTests(unittest.TestCase):
    def test_manifest_configures_all_required_capture_flags(self) -> None:
        manifest = load_manifest("chelva")
        self.assertEqual(manifest.provincia, "Valencia")
        self.assertEqual(manifest.comunidad_autonoma, "comunitat-valenciana")
        self.assertEqual(manifest.portal.base_url, "https://chelva.sedelectronica.es")
        self.assertFalse(manifest.licencias.enabled)
        self.assertFalse(manifest.proyectos.enabled)
        raw = load_yaml(manifest.path)
        self.assertIs(raw["anuncios"]["enabled"], True)
        self.assertEqual(raw["anuncios"]["board_url"], BOARD)

    def test_preserves_non_urbanism_notice_and_explicit_date(self) -> None:
        source = row("00000000-0000-0000-0000-000000000001", "Convocatoria de ayudas", "Anuncios", "11/11/2026")
        records = parse_rows(source, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-11")
        self.assertEqual(records[0]["url"], "https://chelva.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_reads_all_pages_and_deduplicates_by_document_id(self) -> None:
        first = (
            '<table>' + row("00000000-0000-0000-0000-000000000001", "Aviso", "Anuncios", "01/02/2026")
            + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second_row = row("00000000-0000-0000-0000-000000000002", "Bando", "Anuncios", "02/02/2026")
        responses = iter((first, '<ajax-response><component id="rows"><![CDATA[' + second_row + ']]></component></ajax-response>'))
        visited: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [BOARD, "https://chelva.sedelectronica.es/next"])


if __name__ == "__main__":
    unittest.main()
