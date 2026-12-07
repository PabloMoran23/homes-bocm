"""Deterministic contract tests for the Llutxent municipal capture."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


BOARD = "https://llutxent.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{document_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procediment de prova</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Publicació municipal</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


def _page(*rows: str, more: bool = False) -> str:
    button = (
        '<a class="more_results" '
        'onclick="wicketAjaxGet(\'/next-page\');">Mostra més</a>'
        if more else ""
    )
    return '<table>' + "".join(rows) + '</table>' + button


class LlutxentCaptureTests(unittest.TestCase):
    def test_manifest_uses_shared_gestio_board_and_exact_geography(self):
        manifest = load_yaml(Path("data/municipios/llutxent/manifest.yaml"))
        self.assertEqual(manifest["codigo_ine"], "46150")
        self.assertEqual(manifest["provincia"], "Valencia")
        self.assertEqual(manifest["comunidad_autonoma"], "comunitat-valenciana")
        self.assertEqual(manifest["anuncios"]["enabled"], True)
        self.assertEqual(manifest["anuncios"]["board_url"], BOARD)
        self.assertNotIn("lector", manifest["anuncios"])

    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "12345678-1234-1234-1234-123456789abc"
        html = _page(_row(doc_id, "Convocatòria d'ocupació", "Recursos Humans", "03/11/2026"))
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatòria d'ocupació")
        self.assertEqual(notice["categoria"], "Recursos Humans")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-03")

    def test_all_pages_are_followed_and_union_is_complete(self):
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        third_id = "33333333-3333-3333-3333-333333333333"
        pages = [
            _page(_row(first_id, "Aprovació inicial", "Anuncis", "01/10/2026"), more=True),
            _page(_row(second_id, "Convocatòria", "Personal", "02/10/2026"), more=True),
            _page(_row(third_id, "Subvenció", "Subvencions", "03/10/2026")),
        ]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return pages[len(requests) - 1]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(
            {notice["documento_id"] for notice in result.anuncios},
            {first_id, second_id, third_id},
        )


if __name__ == "__main__":
    unittest.main()
