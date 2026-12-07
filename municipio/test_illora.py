"""Íllora adapter and shared Gestiona-board contract tests."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.illora import IlloraAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP/1</td>
    <td class="class_folderName">Procedimiento</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/02/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class IlloraAdapterTests(unittest.TestCase):
    def test_adapter_uses_board_contract(self):
        adapter = IlloraAyuntamientoAdapter("illora")
        expected = BoardResult("https://illora.sedelectronica.es/board/", [{"titulo": "Aviso"}], 0, False)
        with patch("municipio.adapters.illora.read_board", return_value=expected) as reader:
            result = adapter.read_anuncios("https://illora.sedelectronica.es/board/")
        reader.assert_called_once_with("https://illora.sedelectronica.es/board/")
        self.assertEqual(result.anuncios, [{"titulo": "Aviso"}])

    def test_shared_reader_keeps_non_urbanism_notice_across_pages(self):
        first = '<table>' + _row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo", "Empleo Público")
        first += '''</table><a class="more_results" id="pager" onclick="wicketAjaxGet('/ajax/page')">Mostrar más</a>'''
        second = ('<ajax-response><component id="rows">' +
                  _row("22222222-2222-2222-2222-222222222222", "Anuncio de padrón", "Población") +
                  '</component></ajax-response>')
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://illora.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], ["Convocatoria de empleo", "Anuncio de padrón"])
        self.assertEqual(result.anuncios[1]["categoria"], "Población")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-02-01")


if __name__ == "__main__":
    unittest.main()
