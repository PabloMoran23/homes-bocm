import unittest
from unittest.mock import patch

from municipio.adapters.valleseco import BOARDS, VallesecoAyuntamientoAdapter
from municipio.gestiona_board import BoardResult


class VallesecoAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = VallesecoAyuntamientoAdapter("valleseco", {"request_delay_s": 0})

    def test_unions_both_official_notice_boards(self):
        main = {"id": "town-1", "titulo": "Subvención deportiva"}
        society = {"id": "soc-1", "titulo": "Bolsa de empleo"}
        results = {
            BOARDS[0]: BoardResult(BOARDS[0], [main], 0, False),
            BOARDS[1]: BoardResult(BOARDS[1], [society], 0, False),
        }
        with patch("municipio.adapters.valleseco.read_board", side_effect=lambda url, **_: results[url]):
            result = self.adapter.read_anuncios(BOARDS[0])
        self.assertEqual({"town-1", "soc-1"}, {row["id"] for row in result.anuncios})
        self.assertFalse(result.truncated)

    def test_multiple_page_capture_keeps_rows_and_marks_truncation(self):
        # A paginated source returns both pages; an interrupted later page is
        # represented by the shared reader's truncated flag and preserved rows.
        rows = [
            {"id": "page-1", "titulo": "Anuncio de obras"},
            {"id": "page-2", "titulo": "Convocatoria de empleo"},
        ]
        results = {
            BOARDS[0]: BoardResult(BOARDS[0], rows, 1, True),
            BOARDS[1]: BoardResult(BOARDS[1], [], 0, False),
        }
        with patch("municipio.adapters.valleseco.read_board", side_effect=lambda url, **_: results[url]):
            result = self.adapter.read_anuncios(BOARDS[0])
        self.assertEqual(["page-1", "page-2"], [row["id"] for row in result.anuncios])
        self.assertEqual(1, result.clicks)
        self.assertTrue(result.truncated)

    def test_planning_record_has_stable_id_and_no_invented_coordinates(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        import json

        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "proyectos.jsonl"
            self.adapter.backfill_proyectos(path)
            first = json.loads(path.read_text().strip())
            self.adapter.backfill_proyectos(path)
            second = json.loads(path.read_text().strip())
        self.assertEqual(first["id"], second["id"])
        self.assertIsNone(first["lat"])
        self.assertIsNone(first["lon"])


if __name__ == "__main__":
    unittest.main()
