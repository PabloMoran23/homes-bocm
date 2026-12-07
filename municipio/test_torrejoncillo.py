"""Deterministic tests for Torrejoncillo's shared Gestiona board capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">A-1/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        f'<td class="class_description">{title} descripción</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class TorrejoncilloBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first_page = (
            "<table>"
            + _row(first_id, "Oferta de empleo", "Empleo Público", "12/06/2026")
            + '</table><a class="more_results" '
            "onclick=\"wicketAjaxGet('../?page-token=2')\">Mostrar más</a>"
        )
        second_page = (
            "<ajax-response><component id=\"rows\"><![CDATA[<table>"
            + _row(second_id, "Bando de fiestas", "Anuncios", "13/06/2026")
            + "</table>]]></component></ajax-response>"
        )
        visited: list[str] = []

        def fake_fetch(request):
            visited.append(request.full_url)
            return first_page if len(visited) == 1 else second_page

        result = read_board(
            "https://torrejoncillo.sedelectronica.es/board/",
            fetch=fake_fetch,
            delay_s=0,
            sleep=lambda _: None,
        )

        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"] == "Oferta de empleo")
        self.assertEqual(employment["categoria"], "Empleo Público")
        self.assertEqual(employment["fecha_publicacion"], "2026-06-12")
        self.assertEqual(employment["expediente"], "A-1/2026")


if __name__ == "__main__":
    unittest.main()
