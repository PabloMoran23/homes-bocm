from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.pradejon import (
    BANDO_URL,
    BOR_URL,
    PradejonAyuntamientoAdapter,
)
from municipio.gestiona_board import BoardResult


def bor_row(node_id: int, title: str, published: str) -> str:
    return f'''
    <div class="views-row">
      <div class="field field-name-field-document-date"><span>{published}</span></div>
      <div class="field field-name-title"><h2><a href="/node/{node_id}">{title}</a></h2></div>
      <div class="field field-name-body"><p>{title}</p></div>
    </div>'''


class PradejonAdapterTest(unittest.TestCase):
    def test_non_urbanism_notice_keeps_title_and_source_date(self):
        page = "<html><div class='view-content'>" + bor_row(
            501, "Convocatoria de empleo público para auxiliar administrativo", "4 de Marzo de 2026"
        ) + "</div></html>"
        records, following = PradejonAyuntamientoAdapter.parse_bor_page(page, BOR_URL)
        self.assertIsNone(following)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público para auxiliar administrativo")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(records[0]["url"], "https://www.pradejon.es/node/501")

    def test_bor_archive_pagination_is_followed_and_union_is_deduplicated(self):
        page_one_url = BOR_URL
        page_two_url = BOR_URL + "?page=1"
        page_one = """<html><div class='view-content'>
        """ + bor_row(700, "Convocatoria de empleo", "4 de Marzo de 2026") + """
        </div><ul class='pager'><li class='pager-next'><a href='/bor?page=1'>siguiente ›</a></li></ul></html>"""
        page_two = "<html><div class='view-content'>" + bor_row(
            701, "Aprobación inicial del presupuesto", "5 de Marzo de 2026"
        ) + "</div></html>"
        bando = '''<html><div class="node-page"><div class="field-name-body"><h3>Pliego de bar</h3>
        <h3><a title="Pliego PDF" href="/sites/default/files/pliego.pdf">Descarga</a></h3>
        </div></div></html>'''

        def fake_fetch(url):
            if url == BANDO_URL:
                return bando.encode()
            if url == page_one_url:
                return page_one.encode()
            if url == page_two_url or url.startswith(page_two_url + "&"):
                return page_two.encode()
            raise AssertionError(f"Unexpected source page: {url}")

        board_result = BoardResult(
            board_url="https://pradejon.sedelectronica.es/board/",
            anuncios=[{"id": "gestiona-test", "source_system": "gestiona", "titulo": "Subvención municipal", "url": "https://pradejon.sedelectronica.es/preview-document/test"}],
            clicks=0,
            truncated=False,
        )
        adapter = PradejonAyuntamientoAdapter("pradejon", {"fetch": fake_fetch})
        with patch("municipio.adapters.pradejon.read_board", return_value=board_result):
            result = adapter.read_anuncios(board_result.board_url)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 4)
        self.assertEqual({row["source_system"] for row in result.anuncios}, {
            "gestiona", "bando_municipal", "bor_municipal_mirror"
        })
        self.assertEqual(
            [row["fecha_publicacion"] for row in result.anuncios if row["titulo"] == "Aprobación inicial del presupuesto"],
            ["2026-03-05"],
        )

    def test_same_title_and_date_in_two_gazette_records_are_not_lost(self):
        html = "<html><div class='view-content'>" + bor_row(
            801, "Aprobación inicial de una ordenanza", "5 de Marzo de 2026"
        ) + bor_row(802, "Aprobación inicial de una ordenanza", "5 de Marzo de 2026") + "</div></html>"
        records, _ = PradejonAyuntamientoAdapter.parse_bor_page(html, BOR_URL)
        merged = PradejonAyuntamientoAdapter._dedupe(records)
        self.assertEqual(len(merged), 2)


if __name__ == "__main__":
    unittest.main()
