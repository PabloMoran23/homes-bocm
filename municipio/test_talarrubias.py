"""Deterministic tests for the Talarrubias Gestiona notice board configuration."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://talarrubias.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento de prueba</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class TalarrubiasBoardTests(unittest.TestCase):
    def test_manifest_uses_official_gestiona_board_and_disables_unverified_feeds(self):
        raw = load_yaml(Path("data/municipios/talarrubias/manifest.yaml"))
        self.assertEqual(raw["codigo_ine"], "06127")
        self.assertEqual(raw["provincia"], "Badajoz")
        self.assertEqual(raw["comunidad_autonoma"], "extremadura")
        self.assertEqual(raw["anuncios"]["board_url"], "https://talarrubias.sedelectronica.es/board/")
        self.assertTrue(raw["anuncios"]["enabled"])
        self.assertFalse(raw["proyectos"]["enabled"])
        self.assertFalse(raw["licencias"]["enabled"])
        self.assertFalse(raw["schedule"]["enabled"])
        self.assertFalse(raw["geocode"]["jitter_missing"])

    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        doc_id = "12345678-1234-1234-1234-123456789012"
        page = "<table>" + _row(doc_id, "Lista provisional de aspirantes", "Empleo público", "05/12/2026") + "</table>"
        result = read_board(
            "https://talarrubias.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        record = result.anuncios[0]
        self.assertEqual(record["categoria"], "Empleo público")
        self.assertEqual(record["fecha_publicacion"], "2026-12-05")
        self.assertEqual(record["expediente"], "EXP-1")
        self.assertEqual(record["url"], f"https://talarrubias.sedelectronica.es/preview-document/{doc_id}")

    def test_reader_follows_show_more_and_returns_union(self):
        first_id = "12345678-1234-1234-1234-123456789012"
        second_id = "abcdefab-cdef-abcd-efab-cdefabcdefab"
        first = (
            '<table>' + _row(first_id, "Aviso general", "Anuncios", "01/12/2026") +
            '</table><a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<ajax-response><component id="id1"><![CDATA[' + _row(
            second_id, "Acta de órgano municipal", "Órganos de gobierno", "02/12/2026"
        ) + ']]></component></ajax-response>'
        calls: list[str] = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://talarrubias.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
