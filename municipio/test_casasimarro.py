"""Deterministic tests for Casasimarro's shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://casasimarro.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''
    <tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{doc_id[:8]}/2026</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Detalle de {title}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class CasasimarroBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "LISTA PROVISIONAL DE ADMITIDOS",
            "Empleo Público",
            "Selecciones de Personal y Provisiones de Puestos",
            "04/06/2026",
        )
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["procedimiento"], "Selecciones de Personal y Provisiones de Puestos")
        self.assertEqual(notice["fecha_publicacion"], "2026-06-04")
        self.assertEqual(notice["url"], "https://casasimarro.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_pages(self):
        first = _row(
            "22222222-2222-4222-8222-222222222222",
            "Anuncio de información pública",
            "Anuncios",
            "Información Pública",
            "01/03/2026",
        ) + '''<div id="more"><a class="more_results" href="#" onclick="wicketAjaxGet('/board?more=1')">Más publicaciones</a></div>'''
        second = _row(
            "33333333-3333-4333-8333-333333333333",
            "Aprobación definitiva del presupuesto",
            "Hacienda",
            "Presupuesto",
            "02/03/2026",
        )
        responses = iter((first, second))
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Anuncio de información pública", "Aprobación definitiva del presupuesto"
        })


if __name__ == "__main__":
    unittest.main()
