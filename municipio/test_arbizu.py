import unittest
from pathlib import Path
from unittest.mock import patch

from municipio.adapters.arbizu import (
    ArbizuAyuntamientoAdapter,
    PLANNING_URL,
    parse_planning_page,
)
from municipio.gestiona_board import BoardResult, read_board


class ArbizuAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_no_inferred_dates_or_coordinates(self):
        html = "".join(
            f'<a href="/files/pages/2023/{name}.pdf">{title}</a>'
            for title, name in (
                ("PGOU-HAPO", "plan"),
                ("Planoak", "planos"),
                ("Ingurumen azterketa.pdf", "ambiente"),
            )
        )
        row = parse_planning_page(html)[0]
        self.assertEqual(row["url"], PLANNING_URL)
        self.assertIsNone(row["fecha_publicacion"])
        self.assertIsNone(row["lat"])
        self.assertEqual(len(row["documentos"]), 3)

    def test_shared_board_reader_is_used(self):
        adapter = ArbizuAyuntamientoAdapter("arbizu", config={"request_delay_s": 0})
        result = BoardResult("https://arbizu.egoitzaelektronikoa.eus/board/", [], 0, False)
        with patch("municipio.adapters.arbizu.read_board", return_value=result) as reader:
            self.assertIs(adapter.read_anuncios("https://arbizu.egoitzaelektronikoa.eus/board/"), result)
        reader.assert_called_once()

    def test_shared_reader_keeps_non_urbanism_and_follows_more_page(self):
        board = "https://arbizu.egoitzaelektronikoa.eus/board/"
        first = '''<table><tr><td class="class_name"><a href="https://arbizu.egoitzaelektronikoa.eus/preview-document/11111111-1111-4111-8111-111111111111">Convocatoria de empleo</a></td><td class="class_folderCode">EXP/1</td><td class="class_folderName">Empleo</td><td class="class_boardCategory">Personal</td><td class="class_description">Bases</td><td class="class_dateFrom">01/03/2026</td></tr></table><a class="more_results" onclick="wicketAjaxGet('next-page')">Más</a>'''
        second = '''<table><tr><td class="class_name"><a href="https://arbizu.egoitzaelektronikoa.eus/preview-document/22222222-2222-4222-8222-222222222222">Ordenanza fiscal</a></td><td class="class_folderCode">EXP/2</td><td class="class_folderName">Normativa</td><td class="class_boardCategory">Normativa</td><td class="class_description">Aprobación inicial</td><td class="class_dateFrom">02/03/2026</td></tr></table>'''
        responses = iter((first, second))
        result = read_board(board, delay_s=0, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria de empleo", "Ordenanza fiscal"])
        self.assertEqual(result.anuncios[0]["categoria"], "Personal")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-03-01")


if __name__ == "__main__":
    unittest.main()
