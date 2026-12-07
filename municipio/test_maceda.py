"""Deterministic tests for Maceda's shared Gestiona board capture."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.maceda import MacedaAyuntamientoAdapter, parse_official_bandos
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://concellodemaceda.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EX-1/2026</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Public notice description</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">document</a></td></tr>'''


class MacedaNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row(
            "00000000-0000-0000-0000-000000000001",
            "BOLSA DE EMPREGO GES MACEDA",
            "Emprego Público",
            "Seleccións de Persoal e Provisións",
            "06/11/2026",
        )
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["categoria"], "Emprego Público")
        self.assertEqual(notice["procedimiento"], "Seleccións de Persoal e Provisións")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-06")
        self.assertTrue(notice["url"].startswith("https://concellodemaceda.sedelectronica.gal/"))

    def test_explicit_municipal_bando_and_attachment_are_included(self):
        page = '''<div class="card-block"><h5>BANDO municipal</h5>
        <h4>LIMPEZA DE FINCAS</h4><p>Texto oficial do bando.</p>
        <a href="faixasbiomasa.html">PLANOS POR POBOACIÓN</a></div>'''
        rows = parse_official_bandos(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "BANDO municipal")
        self.assertEqual(rows[0]["descripcion"], "Texto oficial do bando.")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.concellodemaceda.org/faixasbiomasa.html")

    def test_reader_follows_next_page_and_deduplicates(self):
        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        first = (
            _row(first_id, "Aviso municipal", "Anuncios", "Avisos", "01/02/2026")
            + '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = _row(second_id, "Bolsa de emprego", "Emprego Público", "Emprego", "02/02/2026")
        requested = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [BOARD, "https://concellodemaceda.sedelectronica.gal/next-page"])


if __name__ == "__main__":
    unittest.main()
