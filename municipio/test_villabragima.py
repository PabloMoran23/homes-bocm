from __future__ import annotations

import unittest

from municipio.adapters.villabragima import parse_plau_inventory
from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://villabragima.sedelectronica.es/board/"


def notice(doc_id: str, title: str, category: str, published: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + published + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class VillabragimaNoticeTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = notice("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo público", "04/12/2026")
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["url"], "https://villabragima.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_second_page(self):
        first = (
            '<table>' + notice("11111111-1111-4111-8111-111111111111", "Edicto", "Otros", "01/12/2026") + '</table>'
            '<div id="pager"><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>'
        )
        second_row = notice("22222222-2222-4222-8222-222222222222", "Anuncio de información pública", "Urbanismo", "02/12/2026")
        second = (
            '<ajax-response><component id="rows"><![CDATA[' + second_row + ']]></component>'
            '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            '</ajax-response>'
        )
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Edicto", "Anuncio de información pública"])

    def test_plau_inventory_preserves_publication_and_agreement_dates(self):
        row = (
            '<table><tr><td><span title="Planeamiento urbanístico">PU</span></td>'
            '<td><span title="Normas Urbanísticas Municipales">NUM</span></td>'
            '<td><a onclick="doGoBoletin(\'296747\', \'47197-PU\')">17/08/2020</a></td>'
            '<td>10/07/2020</td><td>MODIFICACIÓN Nº 4 DE LAS NUM</td>'
            '<td><a href="/PlanPublica/openDocuIndice.do?cDocId=296747">Documento</a></td></tr></table>'
        )
        records = parse_plau_inventory(row)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2020-08-17")
        self.assertEqual(records[0]["fecha_acuerdo"], "2020-07-10")
        self.assertEqual(records[0]["categoria_original"], "PU")
        self.assertEqual(records[0]["documento_id"], "296747")


if __name__ == "__main__":
    unittest.main()
