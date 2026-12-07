"""Deterministic tests for Calatorao's notice-board configuration."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.calatorao import CalatoraoAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


BOARD = "https://calatorao.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">12/2026</td>'
        '<td class="class_folderName">Publicación municipal</td>'
        '<td class="class_boardCategory">'
        + category
        + '</td><td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td></tr>'
    )


class CalatoraoBoardTests(unittest.TestCase):
    def test_adapter_contract_and_non_urbanism_notice(self):
        rows = [
            {
                "id": "calatorao-doc-001",
                "url": BOARD + "preview-document/001",
                "titulo": "Convocatoria de empleo público",
                "categoria": "Empleo Público",
                "fecha_publicacion": "2026-12-01",
            }
        ]
        adapter = CalatoraoAyuntamientoAdapter("calatorao")
        with patch("municipio.adapters.calatorao.read_board", return_value=BoardResult(BOARD, rows, 0, False)):
            result = adapter.read_anuncios(BOARD)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-01")

    def test_shared_reader_collects_a_second_page(self):
        first = (
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria empleo", "Empleo Público")
            + '</tbody></table><div id="pager" class="more_results" '
            'onclick="wicketAjaxGet(\'/next?page=1\')">Mostrar más</div>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("00000000-0000-0000-0000-000000000002", "Anuncio de información pública", "Urbanismo")
            + ']]></component><component id="pager"><![CDATA['
            + '<div id="pager" style="display:none"></div>'
            + ']]></component></ajax-response>'
        )
        visited = []

        def fake_fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria empleo")
        self.assertEqual(result.anuncios[1]["titulo"], "Anuncio de información pública")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
