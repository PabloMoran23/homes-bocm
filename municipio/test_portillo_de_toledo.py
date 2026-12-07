"""Deterministic tests for Portillo de Toledo notice capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://portillodetoledo.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, procedure: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">06/12/2026</td>
      <td><a href="/preview-document/{document_id}">Documento</a></td></tr>'''


class PortilloDeToledoBoardTests(unittest.TestCase):
    def test_reads_notice_without_subject_filter(self):
        page = '<table>' + _row(
            "00000000-0000-0000-0000-000000000001",
            "Corte programado de suministro de agua",
            "Anuncios",
            "Servicios básicos",
        ) + '</table><div class="emptyTable">No hay más resultados</div>'

        result = read_board(BOARD, delay_s=0, fetch=lambda request: page)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Corte programado de suministro de agua")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Servicios básicos")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(notice["url"], "https://portillodetoledo.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_reads_all_pages(self):
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000002", "Aviso municipal", "Anuncios", "Avisos")
            + '</table><a class="more_results" href="#" '
            + "onclick=\"wicketAjaxGet('/next-page')\">Mostrar más</a>"
        )
        second = '<table>' + _row(
            "00000000-0000-0000-0000-000000000003",
            "Aprobación de ordenanza",
            "Normativa",
            "Ordenanzas",
        ) + '</table>'
        pages = [first, second]

        def fetch(_request):
            return pages.pop(0)

        result = read_board(BOARD, delay_s=0, fetch=fetch)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso municipal", "Aprobación de ordenanza"])


if __name__ == "__main__":
    unittest.main()
