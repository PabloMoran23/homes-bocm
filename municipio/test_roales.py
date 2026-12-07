"""Deterministic tests for Roales's official Gestiona notice board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.roales import RoalesAyuntamientoAdapter, _preview_metadata
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str, description: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">{doc_id[:8]}/2026</td>
      <td class="class_folderName">Secretaría General</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{date}</td>
      <td><a href="/preview-document/{doc_id}">Ver</a></td></tr>'''


class RoalesNoticeBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "23445e96-8db6-4dd5-8a0b-3aa71e2a8f19"
        page = _row(doc_id, "Convocatoria de empleo público", "03/12/2026", "Bases de selección de personal")
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(page, "https://roales.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["url"], f"https://roales.sedelectronica.es/preview-document/{doc_id}")

    def test_reader_follows_additional_board_page(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        board = "https://roales.sedelectronica.es/board/"
        first = (_row(first_id, "Anuncio de información pública", "01/12/2026", "Exposición")
                 + """<a id="pager" class="more_results" href="javascript:wicketAjaxGet('/next')">Mostrar más</a>""")
        second_row = _row(second_id, "Aprobación de presupuesto", "02/12/2026", "Presupuesto municipal")
        ajax = ('<ajax-response><component id="rows">' + second_row.replace("&", "&amp;")
                + '</component><component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
                + '</component></ajax-response>')
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else ajax

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})

    def test_preview_keeps_public_copy_link_and_creation_date(self):
        preview = "https://roales.sedelectronica.es/preview-document/example"
        page = '''<div>Fecha de creación 02-dic-2026</div>
          <a href="../?x=public-token">Descargar una copia</a>'''
        attachments, created = _preview_metadata(page, preview)
        self.assertEqual(created, "2026-12-02")
        self.assertEqual(attachments, [{
            "url": "https://roales.sedelectronica.es/?x=public-token",
            "titulo": "Descargar una copia",
        }])


if __name__ == "__main__":
    unittest.main()
