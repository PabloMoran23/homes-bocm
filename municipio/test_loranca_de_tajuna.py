"""Deterministic tests for the Loranca de Tajuña notice configuration."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.loranca_de_tajuna import parse_archive


BOARD = "https://lorancadetajuna.sedelectronica.es/board/"


def row(doc_id: str, title: str, folder: str = "") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://lorancadetajuna.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">{folder}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Aviso municipal</td>
      <td class="class_dateFrom">30/11/2026</td>
    </tr>'''


class LorancaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("2c2dc4d5-2178-4d1f-996b-2017079fde4f", "BANDO CAMPAÑA VACUNACION LEUCEMIA FELINA", "407/2026")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "BANDO CAMPAÑA VACUNACION LEUCEMIA FELINA")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["expediente"], "407/2026")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-30")
        self.assertTrue(records[0]["url"].startswith("https://"))

    def test_reads_all_pages_from_more_results(self):
        first = row("11111111-1111-1111-1111-111111111111", "BANDO PRIMERA PÁGINA") + '''
          <a class="more_results" href="#" onclick="wicketAjaxGet('page-two', null)">Mostrar más</a>'''
        second = row("22222222-2222-2222-2222-222222222222", "AVISO SEGUNDA PÁGINA")
        pages = [first, second]
        requested = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["BANDO PRIMERA PÁGINA", "AVISO SEGUNDA PÁGINA"])

    def test_official_archive_keeps_non_urbanism_items_and_documented_dates(self):
        markup = '''<div class="gw-gopf-col-wrap"><div class="gw-gopf-post-title"><h2>
          <a href="https://loranca.org/wp-content/uploads/2026/11/bando-vacuna.pdf">Bando 16/11/2026 Vacunación</a>
        </h2></div><div class="gw-gopf-post-meta">16 noviembre, 2026</div>
        <div class="gw-gopf-post-excerpt">Campaña de vacunación de mascotas</div></div>'''
        rows = parse_archive(markup)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-16")
        self.assertEqual(rows[0]["descripcion"], "Campaña de vacunación de mascotas")
        self.assertEqual(rows[0]["url"], "https://loranca.org/wp-content/uploads/2026/11/bando-vacuna.pdf")


if __name__ == "__main__":
    unittest.main()
