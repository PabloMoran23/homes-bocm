"""Deterministic regressions for the Benalúa Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.benalua import ARCHIVE_URL, BenaluaAyuntamientoAdapter
from municipio.gestiona_board import BoardResult
from municipio.gestiona_board import read_board


BOARD = "https://benalua.sedelectronica.es/board/"
EMPLOYMENT = """<tr><td class="class_name">Convocatoria de empleo público</td>
<td class="class_folderCode">12/2026</td><td class="class_folderName">Selección</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Bases de la convocatoria</td>
<td class="class_dateFrom">02/12/2026</td><nobr><a href="/preview-document/11111111-1111-4111-8111-111111111111">PDF</a></nobr></tr>"""
OTHER = """<tr><td class="class_name">Aprobación inicial de ordenanza</td>
<td class="class_folderCode">13/2026</td><td class="class_folderName">Normativa</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Información pública</td>
<td class="class_dateFrom">03/12/2026</td><nobr><a href="/preview-document/22222222-2222-4222-8222-222222222222">PDF</a></nobr></tr>"""


class BenaluaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_follows_multiple_pages(self):
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            if len(calls) == 1:
                return (
                    '<div class="board">' + EMPLOYMENT
                    + '<a class="more_results" href="/ajax/page-2" '
                    + 'onclick="wicketAjaxGet(\'/ajax/page-2\')">Mostrar más</a></div>'
                )
            return '<div class="board">' + OTHER + '</div>'

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _delay: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if "empleo" in row["titulo"].lower())
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["expediente"], "12/2026")

    def test_unions_paginated_municipal_archive_notices(self):
        detail_one = "https://www.benalua.es/participacion/anuncios/convocatoria-empleo/"
        detail_two = "https://www.benalua.es/participacion/anuncios/aviso-servicio/"
        pages = {
            ARCHIVE_URL: f'''<div class="resultados_listado"><ul>
              <li class="elementoListado"><a href="{detail_one}">Convocatoria de empleo público</a>
              <span>05 julio 2023</span></li></ul></div>
              <div class="paginacion"><a rel="next" href="?page=2">Siguiente</a></div>''',
            "https://www.benalua.es/participacion/anuncios/?page=2": f'''<div class="resultados_listado"><ul>
              <li class="elementoListado"><a href="{detail_two}">Aviso de servicio municipal</a>
              <span>06 agosto 2023</span></li></ul></div>''',
            detail_one: '''<div class="contenido"><h1>Convocatoria de empleo público</h1>
              <p>miércoles 05 de julio 2023 Bases de selección.</p><a href="/files/bases.pdf">Descargar PDF</a></div>''',
            detail_two: '''<div class="contenido"><h1>Aviso de servicio municipal</h1>
              <p>domingo 06 de agosto 2023</p></div>''',
        }
        requested: list[str] = []

        def fake_board_reader(url: str) -> BoardResult:
            return BoardResult(url, [], 0, False)

        def fake_html(url: str) -> str:
            requested.append(url)
            return pages[url]

        result = BenaluaAyuntamientoAdapter("benalua").read_anuncios(
            "https://benalua.sedelectronica.es/board/",
            fetch_html=fake_html,
            board_reader=fake_board_reader,
        )

        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("https://www.benalua.es/participacion/anuncios/?page=2", requested)
        employment = next(row for row in result.anuncios if "empleo" in row["titulo"].lower())
        self.assertEqual(employment["fecha_publicacion"], "2023-07-05")
        self.assertEqual(employment["adjuntos"][0]["url"], "https://www.benalua.es/files/bases.pdf")


if __name__ == "__main__":
    unittest.main()
