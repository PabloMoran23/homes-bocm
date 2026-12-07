from __future__ import annotations

import unittest

from municipio.adapters.villalon_de_campos import parse_plau_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://villalondecampos.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">{published}</td></tr>'''


class VillalonBoardTests(unittest.TestCase):
    def test_pagination_keeps_non_urbanism_notice(self):
        first = '<table>' + _row('11111111-1111-4111-8111-111111111111', 'Aprobación del presupuesto', 'Hacienda', '02/12/2026') + '</table>'
        first += '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/more-one\')">Mostrar más</a>'
        second = '<table>' + _row('22222222-2222-4222-8222-222222222222', 'Corte de suministro de agua', 'Servicios', '03/12/2026') + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board('https://villalondecampos.sedelectronica.es/board/', fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        budget = next(row for row in result.anuncios if row['titulo'] == 'Aprobación del presupuesto')
        self.assertEqual(budget['categoria'], 'Hacienda')
        self.assertEqual(budget['fecha_publicacion'], '2026-12-02')

    def test_plau_parser_preserves_official_dates_and_links(self):
        page = '''<table><tr><th class="tituloTabla">Libro</th></tr>
        <tr><td><span title="Planeamiento urbanístico">PU</span></td>
        <td><span title="Plan General de Ordenación Urbana">PGOU</span></td>
        <td><a href="#listado" onclick="doGoBoletin('279707', '47214-PU-19941117-279707')">17/11/1994</a></td>
        <td>28/07/1994</td><td><span style="font-weight:bold">PLAN GENERAL DE ORDENACIÓN URBANA</span></td>
        <td><a href="/PlanPublica/openDocuIndice.do?cDocId=279707">Abrir</a></td></tr></table>'''
        records = parse_plau_page(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]['fecha_publicacion'], '1994-11-17')
        self.assertEqual(records[0]['fecha_acuerdo'], '1994-07-28')
        self.assertEqual(records[0]['expediente'], '279707')


if __name__ == '__main__':
    unittest.main()
