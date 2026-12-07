"""Deterministic tests for Zorita's shared Gestiona board configuration."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_manifest


BOARD = "https://zorita.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str, expediente: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
    <td class="class_folderCode">{expediente}</td><td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class ZoritaAdapterTests(unittest.TestCase):
    def test_manifest_configures_all_notices_and_disabled_feeds(self):
        manifest = load_manifest("zorita")
        self.assertEqual(manifest.provincia, "Cáceres")
        self.assertEqual(manifest.comunidad_autonoma, "extremadura")
        self.assertEqual(manifest.portal.adapter,
                         "municipio.adapters.zorita:ZoritaAyuntamientoAdapter")
        from municipio.manifest import load_yaml
        raw = load_yaml(manifest.path)
        self.assertEqual(raw["codigo_ine"], "10219")
        self.assertTrue(raw["anuncios"]["enabled"])
        self.assertEqual(raw["anuncios"]["board_url"], BOARD)
        self.assertFalse(raw["proyectos"]["enabled"])
        self.assertFalse(raw["licencias"]["enabled"])
        self.assertFalse(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])

    def test_reader_keeps_non_urbanism_notice_and_walks_second_page(self):
        first = (
            '<table><tbody>'
            + row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Anuncio cobranza IAE 2026",
                  "Hacienda", "06/12/2026", "552/2026")
            + '</tbody></table><a class="more_results" '
              'onclick="wicketAjaxGet(\'/board?x=1\')">Más publicaciones</a>'
        )
        second = (
            '<ajax-response><component id="page">'
            + row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Bando sobre horario",
                  "Anuncios", "05/12/2026", "553/2026")
            + '</component></ajax-response>'
        )
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return first
            return second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        captured = {item["titulo"]: item for item in result.anuncios}
        notice = captured["Anuncio cobranza IAE 2026"]
        self.assertEqual(notice["categoria"], "Hacienda")
        self.assertEqual(notice["expediente"], "552/2026")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(notice["url"],
                         "https://zorita.sedelectronica.es/preview-document/aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa")
        self.assertIn("Bando sobre horario", captured)


if __name__ == "__main__":
    unittest.main()
