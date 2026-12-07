"""Deterministic tests for the Montizón Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.montizon import MontizonAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://montizon.sedelectronica.es/board/"


def row(title: str, document_id: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Información pública</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción original</td>
      <td class="class_dateFrom">07/02/2026</td>
      <td class="class_endDate">21/02/2026</td>
    </tr>'''


class MontizonBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        doc_id = "177d55f9-46bb-4671-9f09-558b18e77f64"
        page = '<table>' + row("Convocatoria de ayudas al empleo", doc_id, "Ayudas y Subvenciones") + '</table>'
        from municipio.gestiona_board import parse_rows

        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["titulo"], "Convocatoria de ayudas al empleo")
        self.assertEqual(notice["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(notice["procedimiento"], "Información pública")
        self.assertEqual(notice["fecha_publicacion"], "2026-02-07")
        self.assertEqual(notice["fecha_fin"], "2026-02-21")
        self.assertEqual(notice["url"], "https://montizon.sedelectronica.es/preview-document/" + doc_id)
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reader_follows_all_exposed_pages(self):
        first_id = "177d55f9-46bb-4671-9f09-558b18e77f64"
        second_id = "52e3d0f0-0a48-487d-9bb4-f6de93a71c73"
        page_one = f'''<table>{row("Bando municipal", first_id)}</table>
          <a id="more" class="more_results" href="#" onclick="wicketAjaxGet('/next-1')">Más publicaciones</a>'''
        page_two = (
            '<ajax-response>'
            f'<component id="rows"><![CDATA[{row("Convocatoria de empleo", second_id, "Empleo") }]]></component>'
            '<component id="more"><![CDATA[<div id="more" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        requested: list[str] = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return page_one if len(requested) == 1 else page_two

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [BOARD, "https://montizon.sedelectronica.es/next-1"])
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Bando municipal", "Convocatoria de empleo"})

    def test_adapter_uses_shared_board_reader(self):
        adapter = MontizonAyuntamientoAdapter("montizon", base_url="https://montizon.sedelectronica.es")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
