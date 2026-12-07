from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.pozuelo_del_rey import PozueloDelReyAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://pozuelodelrey.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str, *, more: str = "") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://pozuelodelrey.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Bandos</td>
      <td class="class_description">Descripción {title}</td>
      <td class="class_dateFrom">{date}</td>
    </tr>{more}'''


class PozueloDelReyAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_stable_source_id(self):
        html = row("11111111-1111-4111-8111-111111111111", "BANDO LIMPIEZA DE PARCELAS", "27/04/2026")
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        notice = parsed[0]
        self.assertEqual(notice["titulo"], "BANDO LIMPIEZA DE PARCELAS")
        self.assertEqual(notice["categoria"], "Bandos")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["expediente"], "EXP-1")
        self.assertEqual(notice["fecha_publicacion"], "2026-04-27")
        self.assertEqual(notice["url"], "https://pozuelodelrey.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_shared_reader_follows_multiple_publication_pages(self):
        next_page = '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Más publicaciones</a>'
        first = '<table>' + row("11111111-1111-4111-8111-111111111111", "Convocatoria de pleno", "30/11/2026", more=next_page) + '</table>'
        second = '<table>' + row("22222222-2222-4222-8222-222222222222", "BANDO DE AGUA", "01/10/2026") + '</table>'
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Convocatoria de pleno", "BANDO DE AGUA"])

    def test_adapter_delegates_to_shared_reader(self):
        adapter = PozueloDelReyAyuntamientoAdapter("pozuelo-del-rey", {"user_agent": "test-agent"})
        with patch("municipio.adapters.pozuelo_del_rey.read_board") as mocked:
            adapter.read_anuncios(BOARD)
        self.assertEqual(mocked.call_args.args[0], BOARD)
        self.assertEqual(mocked.call_args.kwargs["user_agent"], "test-agent")


if __name__ == "__main__":
    unittest.main()
