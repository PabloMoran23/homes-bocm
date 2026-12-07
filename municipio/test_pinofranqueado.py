from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.pinofranqueado import (
    PinofranqueadoAyuntamientoAdapter,
    parse_planning_record,
)
from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://pinofranqueado.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://pinofranqueado.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td><td class="class_folderName">Publicación</td>
      <td class="class_boardCategory">{category}</td><td class="class_description">Detalle íntegro</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class PinofranqueadoTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("11111111-1111-1111-1111-111111111111", "Convocatoria bolsa de empleo", "Empleo", "04/12/2026")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria bolsa de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("preview-document", rows[0]["url"])

    def test_manages_ajax_pagination_collects_deduplicated_rows(self):
        first = _row("11111111-1111-1111-1111-111111111111", "Bando", "Información", "01/12/2026") + '''
        <div class="more_results" id="more"><button onclick="wicketAjaxGet('../?x=next')">Mostrar más</button></div>'''
        second = '<ajax-response><component id="id11">' + _row(
            "22222222-2222-2222-2222-222222222222", "Bolsa de empleo", "Empleo", "02/12/2026"
        ) + "</component></ajax-response>"
        responses = iter([first, second])

        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_adapter_uses_shared_board_reader_contract(self):
        expected = object()
        adapter = PinofranqueadoAyuntamientoAdapter("pinofranqueado")
        with patch("municipio.adapters.pinofranqueado.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD), expected)
        reader.assert_called_once_with(BOARD)

    def test_planning_record_requires_explicit_sitex_metadata(self):
        page = '''<h1>Plan General Municipal</h1><span>Pinofranqueado</span>
        <table><tr><th>Estado</th><td>Vigente</td></tr>
        <tr><th>Fecha AD</th><td>24/09/2020</td></tr>
        <tr><th>Fecha de publicación AD</th><td>23/08/2022</td></tr>
        <tr><th>Nº de depósito</th><td>CC/043/2022</td></tr></table>'''
        row = parse_planning_record(page)
        self.assertEqual(row["fecha_aprob"], "2020-09-24")
        self.assertEqual(row["fecha_publicacion"], "2022-08-23")
        self.assertEqual(row["expediente"], "CC/043/2022")
        self.assertIsNone(row["geometry"])

    def test_rejects_non_current_or_unrelated_plan(self):
        with self.assertRaises(ValueError):
            parse_planning_record("<h1>Otro documento</h1>")


if __name__ == "__main__":
    unittest.main()
