"""Deterministic tests for Orce's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, folder: str, procedure: str) -> str:
    return f'''<tr><td class="class_name"><span>{title}</span></td>
<td class="class_folderCode">{folder}</td><td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Publicación municipal</td>
<td class="class_dateFrom">06/12/2026</td><td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class OrceBoardTests(unittest.TestCase):
    def test_reads_all_categories_and_follows_next_page(self):
        first = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("11111111-1111-4111-8111-111111111111", "Acta tribunal", "2/2026", "Selecciones de Personal")
            + '</table><a class="more_results" id="pager" onclick="wicketAjaxGet(\'/next\')">Más</a>'
        )
        second = (
            '<table class="AdvertisementBoardListPanel">'
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del plan", "3/2026", "Urbanismo")
            + '</table>'
        )
        responses = [first, second]
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return responses.pop(0)

        result = read_board(
            "https://orce.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
            delay_s=0,
        )

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        titles = {item["titulo"] for item in result.anuncios}
        self.assertIn("Acta tribunal", titles)  # non-urbanism notice retained
        self.assertIn("Aprobación inicial del plan", titles)
        self.assertEqual({item["categoria"] for item in result.anuncios}, {"Anuncios"})
        self.assertTrue(all(item["fecha_publicacion"] == "2026-12-06" for item in result.anuncios))
        self.assertEqual(len({item["id"] for item in result.anuncios}), 2)


if __name__ == "__main__":
    unittest.main()
