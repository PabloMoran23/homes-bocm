"""Deterministic tests for Oria's Gestiona announcement capture contract."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://oria.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr class="class_name"><td class="class_name">'
        f'<a href="https://oria.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a>'
        '</td><td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Descripción</td>'
        f'<td class="class_dateFrom">{published}</td></tr>'
    )


def _more(token: str = "next") -> str:
    return (
        '<a class="more_results" id="pager" href="#" '
        f'onclick="wicketAjaxGet(\'{token}\',null,null)"></a>'
    )


def _ajax(content: str) -> str:
    return '<ajax-response><component id="rows"><![CDATA[' + content + '</component></ajax-response>'


class OriaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_explicit_metadata(self):
        page = (
            '<div>AdvertisementBoardListPanel</div>'
            + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo", "03/04/2026")
            + '<div class="emptyTable">No se han encontrado elementos</div>'
        )
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        row = result.anuncios[0]
        self.assertIn("empleo", row["titulo"].lower())
        self.assertEqual(row["categoria"], "Empleo")
        self.assertEqual(row["fecha_publicacion"], "2026-04-03")
        self.assertEqual(row["url"], "https://oria.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_walks_multiple_pages_and_deduplicates_rows(self):
        ids = [f"00000000-0000-0000-0000-{n:012d}" for n in range(1, 4)]
        first = '<div>AdvertisementBoardListPanel</div>' + _row(ids[0], "Bando de fiestas", "Anuncios", "01/05/2026") + _more()
        second = _ajax(_row(ids[1], "Ordenanza fiscal", "Normas", "02/05/2026") + _more("last"))
        final = _ajax(
            _row(ids[2], "Subvenciones culturales", "Ayudas y Subvenciones", "03/05/2026")
            + '<div id="pager" style="display:none"></div>'
        )
        responses = iter((first, second, final))
        result = read_board(BOARD, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ids)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)


if __name__ == "__main__":
    unittest.main()
