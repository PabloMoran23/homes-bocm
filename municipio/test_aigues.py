"""Deterministic checks for Aigües' Gestiona board configuration and reader."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board
from municipio.manifest import load_manifest


BOARD = "https://aigues.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td class="class_endDate"></td>'
        '<td><a href="https://aigues.sedelectronica.es/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class AiguesBoardTests(unittest.TestCase):
    def test_manifest_uses_official_shared_gestione_board(self):
        manifest = load_manifest("aigues")
        self.assertEqual(manifest.provincia, "Alicante")
        self.assertEqual(manifest.comunidad_autonoma, "comunidad-valenciana")
        self.assertEqual(manifest.portal.adapter, "municipio.adapters.aigues:AiguesAyuntamientoAdapter")
        raw = __import__("municipio.manifest", fromlist=["load_yaml"]).load_yaml(manifest.path)
        self.assertTrue(raw["anuncios"]["enabled"])
        self.assertEqual(raw["anuncios"]["board_url"], BOARD)

    def test_non_urbanism_notice_is_preserved(self):
        page = '<table>' + _row(
            "12345678-1234-1234-1234-123456789012",
            "Convocatoria de pleno ordinario", "Anuncios", "04/12/2026",
        ) + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de pleno ordinario")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_all_pages_are_merged(self):
        first_id = "12345678-1234-1234-1234-123456789012"
        second_id = "87654321-4321-4321-4321-210987654321"
        first = (
            '<table>' + _row(first_id, "Convocatoria de pleno", "Anuncios", "04/12/2026")
            + "</table><a class=\"more_results\" href=\"#\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second = '<table>' + _row(second_id, "Subvención cultural", "Ayudas y Subvenciones", "03/12/2026") + '</table>'
        responses = iter((first, second))
        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Ayudas y Subvenciones")


if __name__ == "__main__":
    unittest.main()
