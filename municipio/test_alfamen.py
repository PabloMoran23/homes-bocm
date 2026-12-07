"""Deterministic tests for Alfamén's Gestiona announcement configuration."""

from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_manifest, load_yaml


BOARD = "https://alfamen.sedelectronica.es/board/"


def row(doc_id: str, title: str, description: str, date: str) -> str:
    return f"""<tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>"""


class AlfamenAnnouncementTests(unittest.TestCase):
    def test_manifest_uses_shared_gestiona_board_and_required_settings(self) -> None:
        manifest = load_manifest("alfamen")
        raw = load_yaml(manifest.path)
        self.assertEqual(raw["codigo_ine"], "50018")
        self.assertEqual(raw["provincia"], "Zaragoza")
        self.assertEqual(raw["comunidad_autonoma"], "aragon")
        self.assertEqual(raw["anuncios"], {"enabled": True, "board_url": BOARD})
        self.assertFalse(manifest.licencias.enabled)
        self.assertFalse(manifest.proyectos.enabled)
        self.assertFalse(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])

    def test_non_urban_notice_and_explicit_date_are_preserved(self) -> None:
        html = row(
            "6cd1bbf3-90a4-4a0e-8690-b94556a57460",
            "CONGRESO MESA A",
            "RESULTADOS DE VOTACIONES A LAS CORTES GENERALES",
            "02/12/2026",
        )
        notice = parse_rows(html, BOARD)[0]
        self.assertEqual(notice["titulo"], "CONGRESO MESA A")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertTrue(notice["url"].startswith("https://alfamen.sedelectronica.es/preview-document/"))

    def test_shared_reader_visits_multiple_pages_and_keeps_both_notice_types(self) -> None:
        first = row(
            "6cd1bbf3-90a4-4a0e-8690-b94556a57460",
            "CONGRESO MESA A",
            "RESULTADOS DE VOTACIONES",
            "02/12/2026",
        ) + '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        second = row(
            "9c60d15d-9680-49a2-9794-3d448733a239",
            "Aprobación inicial de una ordenanza",
            "Exposición pública de ordenanza",
            "26/11/2026",
        )
        responses = iter((first, second))
        requests_seen: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests_seen.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {
            "CONGRESO MESA A", "Aprobación inicial de una ordenanza"
        })
        self.assertEqual(requests_seen[1].full_url, "https://alfamen.sedelectronica.es/next-page")


if __name__ == "__main__":
    unittest.main()
