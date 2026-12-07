"""Deterministic tests for Viana do Bolo's shared Gestiona notice reader."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.viana_do_bolo import parse_projects


BOARD = "https://vianadobolo.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, date: str = "") -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">EXP-1</td>'
        + '<td class="class_folderName">Procedemento Xenérico</td>'
        + '<td class="class_boardCategory">Anuncios</td>'
        + '<td class="class_description">Publicación municipal</td>'
        + ('<td class="class_dateFrom">' + date + '</td>' if date else "")
        + "</tr>"
    )


def _more(path: str) -> str:
    return f'''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('{path}')">Máis publicacións</button></div>'''


class VianaDoBoloBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_source_metadata(self):
        page = _row(
            "11111111-1111-4111-8111-111111111111",
            "CONTA XERAL: aprobación definitiva",
            "02/12/2026",
        )
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "CONTA XERAL: aprobación definitiva")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(row["expediente"], "EXP-1")
        self.assertTrue(row["url"].startswith("https://"))

    def test_reader_follows_all_exposed_pages(self):
        first = (
            _row("11111111-1111-4111-8111-111111111111", "CONTA XERAL")
            + _more("?page-token=second")
        )
        second = _row("22222222-2222-4222-8222-222222222222", "AVISO DE CORTES DE AUGA")
        responses = iter((first, second))
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("?page-token=second", visited[1])
        self.assertEqual(
            {row["titulo"] for row in result.anuncios},
            {"CONTA XERAL", "AVISO DE CORTES DE AUGA"},
        )

    def test_planning_inventory_keeps_only_the_named_municipal_plan(self):
        page = '''
        <p><strong>Plan básico municipal do Concello de Viana do Bolo (Ourense)</strong></p>
        <ul>
          <li><a href="https://www.xunta.gal/dog/Publicados/2024/20240207/AnuncioG0691-240124-0001_gl.html">Anuncio de información pública (DOG) 07/02/2024</a></li>
          <li>Prazo: 2 meses</li>
          <li><a href="https://descargas.xunta.es/plan.zip">Documentación</a></li>
        </ul>
        <p>Plan básico municipal do Concello de Dozón (Pontevedra)</p>
        '''
        rows = parse_projects(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-02-07")
        self.assertEqual(rows[0]["url_documento"], "https://www.xunta.gal/dog/Publicados/2024/20240207/AnuncioG0691-240124-0001_gl.html")


if __name__ == "__main__":
    unittest.main()
