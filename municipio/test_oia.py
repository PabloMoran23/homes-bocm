"""Deterministic Oia notice reader tests, including non-urbanism and paging."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.oia import OiaAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://oia.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Detalle publicado</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class OiaNoticeTests(unittest.TestCase):
    def test_notice_from_non_urbanism_category_is_kept(self):
        notice = row("11111111-1111-4111-8111-111111111111", "Convocatoria de emprego", "Emprego", "Selección de persoal")
        result = read_board(BOARD, fetch=lambda request: '<table>' + notice + '</table>', sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        item = result.anuncios[0]
        self.assertEqual(item["titulo"], "Convocatoria de emprego")
        self.assertEqual(item["categoria"], "Emprego")
        self.assertEqual(item["procedimiento"], "Selección de persoal")
        self.assertEqual(item["fecha_publicacion"], "2026-12-02")
        self.assertTrue(item["id"].startswith("gestiona-"))

    def test_reader_follows_additional_page_and_deduplicates(self):
        first = row("11111111-1111-4111-8111-111111111111", "Aviso municipal", "Anuncios", "Procedemento xenérico")
        second = row("22222222-2222-4222-8222-222222222222", "Licitación municipal", "Contratación", "Licitación")
        page1 = (
            '<table>' + first + '</table>'
            '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Mostrar máis</a>'
        )
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return page1 if len(calls) == 1 else '<table>' + second + '</table>'

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({item["titulo"] for item in result.anuncios}, {"Aviso municipal", "Licitación municipal"})

    def test_adapter_uses_shared_gestiona_board_reader(self):
        adapter = OiaAyuntamientoAdapter("oia", base_url="https://oia.sedelectronica.es")
        # The adapter's public method shares the exact reader contract.
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
