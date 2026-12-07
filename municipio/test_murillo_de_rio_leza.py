"""Deterministic tests for Murillo de Río Leza municipal adapter."""
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.murillo_de_rio_leza import MurilloDeRioLezaAdapter
from municipio.gestiona_board import BoardResult, parse_rows


class MurilloDeRioLezaAdapterTest(unittest.TestCase):
    def setUp(self):
        self.adapter = MurilloDeRioLezaAdapter("murillo-de-rio-leza", base_url="https://murilloderioleza.sedelectronica.es")

    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        page = '''<table><tr><td class="class_name">Listado de número de electores</td>
        <td class="class_folderCode">264/2026</td><td class="class_folderName">Procedimiento Genérico</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Censo electoral</td>
        <td class="class_dateFrom">13/11/2026</td><td class="class_dateTo">20/11/2026</td>
        <a href="/preview-document/599cc627-a7dc-42e3-9f66-1eac886f94a7">Documento</a></tr></table>'''
        rows = parse_rows(page, "https://murilloderioleza.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-13")
        self.assertEqual(rows[0]["fecha_fin"], "2026-11-20")
        self.assertEqual(rows[0]["url"], "https://murilloderioleza.sedelectronica.es/preview-document/599cc627-a7dc-42e3-9f66-1eac886f94a7")

    def test_shared_reader_result_preserves_pagination_and_all_pages(self):
        simulated = BoardResult(
            board_url="https://murilloderioleza.sedelectronica.es/board/",
            anuncios=[{"id": "notice-1", "titulo": "Bando"}, {"id": "notice-2", "titulo": "Proceso selectivo"}],
            clicks=1,
            truncated=False,
        )
        with patch("municipio.adapters.murillo_de_rio_leza.read_board", return_value=simulated) as reader:
            result = self.adapter.read_anuncios(simulated.board_url)
        reader.assert_called_once_with(simulated.board_url)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["id"] for row in result.anuncios], ["notice-1", "notice-2"])

    def test_planning_inventory_is_deterministic_without_invented_dates(self):
        with tempfile.TemporaryDirectory() as tmp:
            output = Path(tmp) / "proyectos.jsonl"
            self.adapter.backfill_proyectos(output)
            first = output.read_text(encoding="utf-8")
            self.adapter.backfill_proyectos(output)
            self.assertEqual(output.read_text(encoding="utf-8"), first)
            self.assertEqual(first.count("\n"), 2)
            self.assertNotIn("fecha", first)


if __name__ == "__main__":
    unittest.main()
