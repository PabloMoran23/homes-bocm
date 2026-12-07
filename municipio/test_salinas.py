"""Deterministic tests for Salinas configuration and shared Gestiona parsing."""
from __future__ import annotations

import unittest
from pathlib import Path
from urllib.request import Request

from municipio.adapters.salinas import SalinasAyuntamientoAdapter
from municipio.gestiona_board import read_board
from municipio.manifest import load_yaml


def _row(doc_id: str, title: str, procedure: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class SalinasAdapterTests(unittest.TestCase):
    def test_manifest_configures_all_notices_and_disables_unverified_feeds(self):
        manifest = load_yaml(Path(__file__).parents[1] / "data/municipios/salinas/manifest.yaml")
        self.assertEqual(manifest["codigo_ine"], "03116")
        self.assertEqual(manifest["provincia"], "Alicante")
        self.assertEqual(manifest["comunidad_autonoma"], "comunidad-valenciana")
        self.assertEqual(manifest["anuncios"]["enabled"], True)
        self.assertEqual(manifest["anuncios"]["board_url"], "https://salinas.sedelectronica.es/board/")
        self.assertFalse(manifest["proyectos"]["enabled"])
        self.assertFalse(manifest["licencias"]["enabled"])
        self.assertFalse(manifest["schedule"]["enabled"])
        self.assertFalse(manifest["geocode"]["jitter_missing"])

    def test_parser_keeps_a_non_urbanism_notice_and_original_procedure(self):
        page = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Anuncio de adjudicación de contrato",
            "Contrataciones",
            "Anuncios",
        ) + '</table>'
        rows = read_board(
            "https://salinas.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        ).anuncios
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio de adjudicación de contrato")
        self.assertEqual(rows[0]["procedimiento"], "Contrataciones")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")

    def test_reader_visits_a_second_page_and_unions_notices(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Bando", "Alcaldía", "Avisos") + '</table>'
            "<div id=\"pager\"><a class=\"more_results\" onclick=\"wicketAjaxGet('/next', null, null)\">Más</a></div>"
        )
        second = (
            '<ajax-response><component id="rows">'
            + _row("22222222-2222-4222-8222-222222222222", "Oferta de empleo", "Empleo", "Personal")
            + '</component></ajax-response>'
        )
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(
            "https://salinas.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando", "Oferta de empleo"})

    def test_unavailable_planning_methods_write_deterministic_empty_output(self):
        import tempfile

        adapter = SalinasAyuntamientoAdapter("salinas")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "proyectos.jsonl"
            result = adapter.backfill_proyectos(output)
            self.assertEqual(result["status"], "disabled")
            self.assertEqual(output.read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
