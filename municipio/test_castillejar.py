from __future__ import annotations

import unittest
import urllib.request
from unittest.mock import patch

from municipio.adapters.castillejar import CastillejarAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://castillejar.sedelectronica.es/board/"


def _row(document_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">EXP-1</td>
<td class="class_folderName">Procedimiento municipal</td>
<td class="class_boardCategory">{category}</td>
<td class="class_description">Descripción</td>
<td class="class_dateFrom">{date}</td>
<td><a href="/preview-document/{document_id}">Documento</a></td></tr>'''


class CastillejarAdapterTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_metadata(self):
        fixture = _row(
            "b0977d59-376b-4d2a-8d55-f8ef37e82c80",
            "Anuncio de la convocatoria",
            "Anuncios",
            "30/11/2026",
        )
        with patch("municipio.adapters.castillejar.read_board") as reader:
            adapter = CastillejarAyuntamientoAdapter("castillejar")
            adapter.read_anuncios(BOARD)
            reader.assert_called_once_with(BOARD, delay_s=0.4, insecure_ssl=False)

        rows = read_board(
            BOARD,
            fetch=lambda request: fixture,
            delay_s=0,
            sleep=lambda _: None,
        ).anuncios
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio de la convocatoria")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-30")
        self.assertIn("sedelectronica.es/preview-document/", rows[0]["url"])

    def test_shared_reader_visits_each_exposed_page(self):
        page1 = _row("00000000-0000-0000-0000-000000000001", "Convocatoria", "Anuncios", "30/11/2026")
        page2 = _row("00000000-0000-0000-0000-000000000002", "Oferta de empleo", "Recursos humanos", "09/11/2026")
        page3 = _row("00000000-0000-0000-0000-000000000003", "Ordenanza", "Normativa", "01/10/2026")
        responses = {
            BOARD: page1 + '<a class="more_results" onclick="wicketAjaxGet(\'/next-1\')">Mostrar más</a>',
            "https://castillejar.sedelectronica.es/next-1": page2 + '<a class="more_results" onclick="wicketAjaxGet(\'/next-2\')">Mostrar más</a>',
            "https://castillejar.sedelectronica.es/next-2": page3,
        }
        visited: list[str] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            visited.append(request.full_url)
            return responses[request.full_url]

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(visited, [BOARD, "https://castillejar.sedelectronica.es/next-1", "https://castillejar.sedelectronica.es/next-2"])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.anuncios[1]["categoria"], "Recursos humanos")
        self.assertEqual(result.anuncios[2]["fecha_publicacion"], "2026-10-01")


if __name__ == "__main__":
    unittest.main()
