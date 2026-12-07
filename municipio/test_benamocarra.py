"""Deterministic tests for the Benamocarra municipal capture setup."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.manifest import load_yaml


BOARD = "https://benamocarra.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-7/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">02/12/2026</td></tr>'
    )


class BenamocarraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_source_metadata(self):
        # An employment notice demonstrates that collection is not restricted
        # to planning subjects or a chosen category.
        page = _row(
            "febb6e19-7a1d-41ec-a2b4-9d1600eba20e",
            "Bases para una plaza de auxiliar administrativo",
            "Empleo público",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertEqual(notice["titulo"], "Bases para una plaza de auxiliar administrativo")
        self.assertEqual(notice["categoria"], "Empleo público")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(
            notice["url"],
            "https://benamocarra.sedelectronica.es/preview-document/febb6e19-7a1d-41ec-a2b4-9d1600eba20e",
        )

    def test_reader_follows_next_page_and_returns_union(self):
        first = (
            _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo")
            + '<a id="pager" class="more_results" '
            'href="javascript:wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = _row("22222222-2222-4222-8222-222222222222", "Aviso sobre horario de verano")
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {item["titulo"] for item in result.anuncios},
            {"Convocatoria de empleo", "Aviso sobre horario de verano"},
        )

    def test_manifest_uses_official_gestiona_board_and_required_flags(self):
        path = Path(__file__).resolve().parents[1] / "data/municipios/benamocarra/manifest.yaml"
        manifest = load_yaml(path)
        self.assertEqual(manifest["codigo_ine"], "29027")
        self.assertEqual(manifest["provincia"], "Málaga")
        self.assertEqual(manifest["comunidad_autonoma"], "andalucia")
        self.assertEqual(manifest["anuncios"], {
            "enabled": True,
            "board_url": BOARD,
        })
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])


if __name__ == "__main__":
    unittest.main()
