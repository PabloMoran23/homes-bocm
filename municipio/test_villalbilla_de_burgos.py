"""Deterministic tests for the municipal notice board configuration."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}" title="{title}">{title}</a>'
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso municipal</td>'
        f'<td class="class_dateFrom">{published}</td></tr>'
    )


class VillalbillaDeBurgosBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first_page = (
            '<table class="AdvertisementBoardListPanel">'
            + _row(first_id, "Convocatoria de empleo", "Empleo", "03/12/2026")
            + '</table><div class="more_results" id="pager">'
            + '<a onclick="wicketAjaxGet(\'/next-page\')">Más</a></div>'
        )
        second_page = (
            '<ajax-response><component id="results"><![CDATA['
            + _row(second_id, "Aprobación de ordenanza", "Ordenanzas", "02/12/2026")
            + ']]></component></ajax-response>'
        )
        responses = iter((first_page, second_page))
        requests: list[str] = []

        def fetch(request):
            requests.append(request.full_url)
            return next(responses)

        result = read_board(
            "https://villalbilladeburgos.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de empleo")
        self.assertEqual(employment["categoria"], "Empleo")
        self.assertEqual(employment["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-03")
        self.assertTrue(employment["url"].startswith("https://villalbilladeburgos.sedelectronica.es/preview-document/"))


if __name__ == "__main__":
    unittest.main()
