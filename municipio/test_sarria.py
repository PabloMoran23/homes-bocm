from __future__ import annotations

import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.sarria import SarriaAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class SarriaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        rows = parse_rows(_row("11111111-1111-1111-1111-111111111111", "Convocatoria de emprego"),
                          "https://sarria.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de emprego")

    def test_shared_reader_visits_second_page(self):
        board = "https://sarria.sedelectronica.es/board/"
        first = (_row("11111111-1111-1111-1111-111111111111", "Aviso municipal") +
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/more-1\')">Mostrar más</a>')
        second = '<ajax-response><component id="items"><![CDATA[' + _row(
            "22222222-2222-2222-2222-222222222222", "Subvención publicada") + ']]></component></ajax-response>'
        responses = iter((first, second))
        with patch("municipio.gestiona_board._opener"):
            result = read_board(board, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)

    def test_planning_output_is_separate_and_deterministic(self):
        adapter = SarriaAyuntamientoAdapter("sarria")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "proyectos.jsonl"
            result = adapter.backfill_proyectos(output)
            first = output.read_text(encoding="utf-8")
            adapter.backfill_proyectos(output)
            self.assertEqual(first, output.read_text(encoding="utf-8"))
            self.assertEqual(result["rows"], 1)
            self.assertIn("sarria-plan-normas-subsidiarias", first)


if __name__ == "__main__":
    unittest.main()
