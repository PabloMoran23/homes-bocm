"""Deterministic tests for the Lagartera Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.manifest import load_manifest


BOARD = "https://lagartera.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://lagartera.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">{doc_id[:3]}/2026</td><td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">{category}</td><td class="class_dateFrom">{date}</td></tr>'''


class LagarteraBoardTests(unittest.TestCase):
    def test_manifest_configures_all_public_gestiona_notices(self):
        manifest = load_manifest("lagartera")
        self.assertEqual(manifest.provincia, "Toledo")
        self.assertEqual(manifest.comunidad_autonoma, "castilla-la-mancha")
        self.assertEqual(manifest.portal.adapter, "municipio.adapters.lagartera:LagarteraAyuntamientoAdapter")
        self.assertEqual(manifest.portal.config["board_url"], BOARD)

    def test_non_urbanism_employment_notice_preserves_source_fields(self):
        page = row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo Público", "Procedimiento Genérico", "06/12/2026")
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertEqual(notice["url"], "https://lagartera.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_multiple_wicket_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        token = "../?page-token"
        first = row(first_id, "Edicto de exposición", "Anuncios", "Procedimiento Genérico", "01/12/2026") + f'''<a id="pager" class="more_results" onclick="wicketAjaxGet('{token}')">Más</a>'''
        second = row(second_id, "Convocatoria de empleo", "Empleo Público", "Selección", "02/12/2026") + f'''<a id="pager2" class="more_results" onclick="wicketAjaxGet('../?last-token')">Más</a>'''
        finished = '<ajax-response><component id="pager2"><![CDATA[<div id="pager2" style="display:none"></div>]]></component></ajax-response>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return (first, second, finished)[len(calls) - 1]

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
