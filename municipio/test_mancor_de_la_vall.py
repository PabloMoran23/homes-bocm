from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.mancor_de_la_vall import parse_planning_page


def _row(doc_id: str, title: str, procedure: str = "Anuncis") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">Anuncis</td>'
        '<td class="class_dateFrom">04/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


class MancorAdapterTests(unittest.TestCase):
    def test_planning_page_requires_official_named_record_and_keeps_documents(self):
        page = '''<html><h1>Aprovació provisional modificació puntual núm. 3 de les NNSS</h1>
        <p>Planejament urbanístic municipal.</p>
        <div><h3>Memòria tècnica</h3><span>23/06/2023</span>
        <a href="/sites/cilma_mancor_de_la_vall/files/2026-05/planning.pdf">Document</a></div></html>'''
        row, = parse_planning_page(page)
        self.assertEqual(row["fase"], "aprobación provisional")
        self.assertEqual(row["fecha_publicacion"], None)
        self.assertEqual(len(row["documentos"]), 1)
        self.assertEqual(row["documentos"][0]["titulo"], "Memòria tècnica")
        self.assertEqual(row["documentos"][0]["fecha_documento"], "2023-06-23")
        self.assertTrue(row["id"].startswith("mancor-proy-"))

    def test_non_urbanism_notice_is_not_filtered(self):
        html = _row("11111111-1111-1111-1111-111111111111", "Borsa de treballador familiar", "Seleccions de Personal")
        rows = parse_rows(html, "https://mancordelavall.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Borsa de treballador familiar")
        self.assertEqual(rows[0]["procedimiento"], "Seleccions de Personal")

    def test_shared_reader_visits_second_page_and_unions_notices(self):
        board = "https://mancordelavall.sedelectronica.es/board/"
        first = ('<div id="pager"><a class="more_results" '
                 'onclick="wicketAjaxGet(\'/board/page-2\')">Més</a></div>' +
                 _row("11111111-1111-1111-1111-111111111111", "Borsa de treballador familiar"))
        second = ('<div id="pager"></div>' +
                  _row("22222222-2222-2222-2222-222222222222", "Aprovació de modificació de les NNSS"))
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(board, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Borsa de treballador familiar", "Aprovació de modificació de les NNSS"
        })


if __name__ == "__main__":
    unittest.main()
