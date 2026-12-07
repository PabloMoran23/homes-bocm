"""Deterministic contract tests for El Bosque's Gestiona notice source."""
from __future__ import annotations

import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.adapters.el_bosque import ElBosqueAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_dateFrom">{date}</td>
      <td><a href="/preview-document/{doc_id}">ver</a></td></tr>'''


class ElBosqueNoticeTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self) -> None:
        adapter = ElBosqueAyuntamientoAdapter("el-bosque", base_url="https://elbosque.sedelectronica.es")
        expected = BoardResult("https://elbosque.sedelectronica.es/board/", [], 0, False)
        with patch("municipio.adapters.el_bosque.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(expected.board_url), expected)
        reader.assert_called_once_with(expected.board_url)

    def test_collects_non_urbanism_notice_across_pages(self) -> None:
        board = "https://elbosque.sedelectronica.es/board/"
        first_row = _row("11111111-1111-4111-8111-111111111111", "Bases bolsa auxiliar", "Empleo", "Selecciones de Personal", "18/11/2026")
        second_row = _row("22222222-2222-4222-8222-222222222222", "Presupuesto municipal", "Presupuesto", "Aprobación del Presupuesto", "12/11/2026")
        first = f'''<div class="results"><table>{first_row}</table></div>
          <a class="more_results" id="more" href="#" onclick="wicketAjaxGet('/board/?wicket:interface=:1:more::IBehaviorListener:0:')">Mostrar más</a>'''
        second = f'<ajax-response><component id="rows"><![CDATA[{second_row}]]></component></ajax-response>'
        responses = iter((first, second))
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        row = next(item for item in result.anuncios if item["titulo"] == "Bases bolsa auxiliar")
        self.assertEqual(row["categoria"], "Empleo")
        self.assertEqual(row["procedimiento"], "Selecciones de Personal")
        self.assertEqual(row["fecha_publicacion"], "2026-11-18")
        self.assertEqual(row["url"], "https://elbosque.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")


if __name__ == "__main__":
    unittest.main()
