"""Deterministic tests for Purullena's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, date: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://purullena.sedelectronica.es/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1/2026</td>
      <td class="class_folderName">Anuncios generales</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">{title} descripción</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class PurullenaGestionaTests(unittest.TestCase):
    def test_reads_all_categories_and_follows_pagination(self) -> None:
        doc_one = "11111111-1111-4111-8111-111111111111"
        doc_two = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(doc_one, "APROBACIÓN DEFINITIVA DEL PRESUPUESTO", "03/02/2026")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second = '<table>' + _row(doc_two, "BOLSA DE EMPLEO TEMPORAL", "04/02/2026") + "</table>"
        pages = [first, second]
        requests_seen: list[urllib.request.Request] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests_seen.append(request)
            return pages.pop(0)

        result = read_board(
            "https://purullena.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["APROBACIÓN DEFINITIVA DEL PRESUPUESTO", "BOLSA DE EMPLEO TEMPORAL"],
        )
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-02-03")
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-02-04")
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Anuncios generales")


if __name__ == "__main__":
    unittest.main()
