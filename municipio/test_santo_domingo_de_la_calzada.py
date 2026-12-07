"""Deterministic parser and pagination tests for Santo Domingo de la Calzada."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.santo_domingo_de_la_calzada import SantoDomingoDeLaCalzadaAdapter
from municipio.gestiona_board import read_board

BOARD = "https://santodomingodelacalzada.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class SantoDomingoDeLaCalzadaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        doc_id = "d42576a7-8d1f-461c-a9c8-926e9070d7da"
        page = row(doc_id, "Edicto de cobranza", "Anuncios", "04/12/2026")
        records = SantoDomingoDeLaCalzadaAdapter.parse_board_page(page, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["fecha_publicacion"], "2026-12-04")
        self.assertEqual(record["expediente"], "EXP/1")
        self.assertEqual(record["url"], "https://santodomingodelacalzada.sedelectronica.es/preview-document/" + doc_id)
        self.assertTrue(record["id"].startswith("gestiona-"))

    def test_shared_reader_follows_second_page(self):
        first = (row("00000000-0000-0000-0000-000000000001", "Bando", "Bandos", "01/12/2026") +
                 '<a class="more_results" href="/wicket/ajax?step=2" onclick="wicketAjaxGet(\'/wicket/ajax?step=2\');">Mostrar más</a>')
        second = row("00000000-0000-0000-0000-000000000002", "Anuncio de empleo", "Empleo", "02/12/2026")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Bando", "Anuncio de empleo"])
        self.assertEqual(result.anuncios[1]["categoria"], "Empleo")


if __name__ == "__main__":
    unittest.main()
