"""Deterministic tests for Aroche's municipal board configuration/parser."""
from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.aroche import ArocheAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://aroche.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="https://aroche.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">163/2026</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">{date}</td></tr>
    '''


class ArocheBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_procedure_category_and_date(self):
        doc_id = "d373741e-b1e8-4fb6-b6bf-edb728885a50"
        page = row(
            doc_id,
            "Anuncio nuevo tribunal selección",
            "Selecciones de Personal y Provisiones de Puestos",
            "Anuncios",
            "05/11/2026",
        )
        with patch("municipio.adapters.aroche.read_board") as reader:
            reader.return_value = read_board(
                BOARD,
                fetch=lambda request: page,
                delay_s=0,
            )
            result = ArocheAyuntamientoAdapter("aroche").read_anuncios(BOARD)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Anuncio nuevo tribunal selección")
        self.assertEqual(notice["procedimiento"], "Selecciones de Personal y Provisiones de Puestos")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-05")
        self.assertEqual(notice["url"], f"https://aroche.sedelectronica.es/preview-document/{doc_id}")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_follows_multiple_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = f'''<table>{row(first_id, "Edicto", "Disposiciones Normativas", "Anuncios", "01/12/2026")}</table>
        <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/board?x=next')">Mostrar más</a></div>'''
        second = f'''<ajax-response><component id="rows"><![CDATA[{row(second_id, "Licitación barra", "Contrataciones Patrimoniales", "Anuncios", "02/12/2026")}]]></component></ajax-response>'''
        responses = iter([first, second])
        requests_seen = []

        def fetch(request):
            requests_seen.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
