from __future__ import annotations

import tempfile
import unittest
import urllib.request
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.daya_nueva import DayaNuevaAyuntamientoAdapter
from municipio.gestiona_board import read_board


class DayaNuevaAdapterTests(unittest.TestCase):
    def test_reads_all_categories_including_non_urbanism(self):
        adapter = DayaNuevaAyuntamientoAdapter("daya-nueva", base_url="https://dayanueva.sedelectronica.es")
        expected = object()
        with patch("municipio.adapters.daya_nueva.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios("https://dayanueva.sedelectronica.es/board/"), expected)
        reader.assert_called_once_with("https://dayanueva.sedelectronica.es/board/")

    def test_shared_reader_follows_multiple_pages(self):
        board = "https://dayanueva.sedelectronica.es/board/"
        row1 = '<tr><td class="class_name">Circular Recogida Bono-Consumo</td><td class="class_description">Aviso general</td><td class="class_dateFrom">27/11/2026</td></tr>'
        row2 = '<tr><td class="class_name">Aprobación inicial del presupuesto</td><td class="class_description">Información pública</td><td class="class_dateFrom">01/12/2026</td></tr>'
        first = (f'<div id="rows">{row1}</div><a class="more_results" href="#" '
                 'onclick="wicketAjaxGet(\'/next-2\')">Mostrar más</a>')
        second = f'<div id="rows">{row1}{row2}</div>'
        requests = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {
            "Circular Recogida Bono-Consumo", "Aprobación inicial del presupuesto"
        })

    def test_disabled_feeds_write_deterministic_empty_files(self):
        adapter = DayaNuevaAyuntamientoAdapter("daya-nueva")
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "out.jsonl"
            result = adapter.backfill_proyectos(path)
            self.assertTrue(result["disabled"])
            self.assertEqual(path.read_text(encoding="utf-8"), "")


if __name__ == "__main__":
    unittest.main()
