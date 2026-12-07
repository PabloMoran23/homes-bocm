"""Deterministic tests for the Sorbas municipal adapter."""
from __future__ import annotations

import unittest

from municipio.adapters.sorbas import parse_board_page, parse_wicket_response


class SorbasBoardParserTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_original_metadata(self):
        page = '''
        <table class="AdvertisementBoardListPanel"><tr class="headers"><th>Documento</th></tr>
        <tr><td class="class_name"><a href="/preview-document/11111111-2222-3333-4444-555555555555">Convocatoria de la Junta</a></td>
        <td class="class_folderCode">JGL/2026/22</td><td class="class_folderName">Convocatoria de La Junta de Gobierno Local</td>
        <td class="class_boardCategory">Órganos de gobierno</td><td class="class_description">Sesión ordinaria</td>
        <td class="class_dateFrom">04/12/2026</td></tr></table>'''
        rows, next_url, recognized = parse_board_page(page, "https://sede.sorbas.es/board")
        self.assertTrue(recognized)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["id"], "sorbas-board-11111111-2222-3333-4444-555555555555")
        self.assertEqual(row["categoria"], "Órganos de gobierno")
        self.assertEqual(row["procedimiento"], "Convocatoria de La Junta de Gobierno Local")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["url"], "https://sede.sorbas.es/preview-document/11111111-2222-3333-4444-555555555555")

    def test_parses_ajax_page_and_pagination_control(self):
        response = '''<?xml version="1.0"?><ajax-response>
        <component id="row"><![CDATA[<tr><td class="class_name"><a href="/preview-document/aaaaaaaa-bbbb-cccc-dddd-eeeeeeeeeeee">Anuncio Pliegos</a></td>
        <td class="class_folderCode">42/2026</td><td class="class_folderName">Contratación</td><td class="class_boardCategory">Contratación de Servicios</td>
        <td class="class_description">Pliego de cláusulas</td><td class="class_dateFrom">01/11/2026</td></tr>]]></component>
        <component id="more"><![CDATA[<div class="more_results"><button onclick="wicketAjaxGet('?x=next-token',null)">Mostrar más</button></div>]]></component>
        </ajax-response>'''
        rows, next_url, valid = parse_wicket_response(response, "https://sede.sorbas.es/board")
        self.assertTrue(valid)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Contratación de Servicios")
        self.assertEqual(next_url, "https://sede.sorbas.es/board?x=next-token")


if __name__ == "__main__":
    unittest.main()
