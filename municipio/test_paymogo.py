"""Deterministic tests for Paymogo's notice-board adapter."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.paymogo import PaymogoAyuntamientoAdapter
from municipio.gestiona_board import read_board


BOARD = "https://paymogo.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str = "02/12/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Publicación municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class PaymogoBoardTests(unittest.TestCase):
    def test_adapter_delegates_to_shared_reader(self):
        adapter = PaymogoAyuntamientoAdapter("paymogo", {"request_delay_s": 0})
        calls = []

        def fake_read(url, **kwargs):
            calls.append((url, kwargs))
            return object()

        # Patch the adapter's module binding; the adapter still passes through
        # the configured official board URL without adding filters.
        import municipio.adapters.paymogo as module
        original = module.read_board
        try:
            module.read_board = fake_read
            result = adapter.read_anuncios(BOARD)
        finally:
            module.read_board = original
        self.assertIsNotNone(result)
        self.assertEqual(calls[0][0], BOARD)
        self.assertEqual(calls[0][1]["delay_s"], 0.4)  # zero uses shared default

    def test_non_urbanism_notice_is_kept(self):
        doc_id = "12345678-1234-1234-1234-123456789abc"
        page = '<table>' + _row(doc_id, "CONVOCATORIA JUNTA DE GOBIERNO LOCAL", "Órganos de Gobierno") + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "CONVOCATORIA JUNTA DE GOBIERNO LOCAL")
        self.assertEqual(notice["categoria"], "Órganos de Gobierno")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertTrue(notice["url"].startswith("https://paymogo.sedelectronica.es/preview-document/"))

    def test_paginates_and_deduplicates(self):
        first_id = "12345678-1234-1234-1234-123456789abc"
        second_id = "abcdefab-1234-1234-1234-123456789abc"
        first = (
            '<div id="pager"><a class="more_results" '
            'href="/ajax?page=2" onclick="wicketAjaxGet(\'/ajax?page=2\')">Más</a></div>'
            '<table>' + _row(first_id, "BASES DE CONVOCATORIA", "Empleo Público") + '</table>'
        )
        response = (
            '<ajax-response>'
            '<component id="rows"><![CDATA[' +
            _row(second_id, "APROBACIÓN DE PROYECTO", "Urbanismo") +
            _row(first_id, "BASES DE CONVOCATORIA", "Empleo Público") +
            ']]></component>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else response

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("/ajax?page=2", calls[1])
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Empleo Público", "Urbanismo"})


if __name__ == "__main__":
    unittest.main()
