from __future__ import annotations

import unittest

from municipio.adapters.llorenc_del_penedes import parse_archive, parse_planning
from municipio.gestiona_board import read_board


def _row(title: str, document_id: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procediment Genèric</td>'
        '<td class="class_boardCategory">Anuncis</td>'
        '<td class="class_description">Publicació municipal</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + document_id + '">document</a></td></tr>'
    )


class LlorencDelPenedesAdapterTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_notice_and_explicit_fields(self):
        html = """<table><tr><th>Data</th><th>Títol</th><th>Descripció</th><th>Edicte</th>
        <th>Paraules</th><th>Retirada</th><th>Expedient</th><th>Extern</th><th>Codi</th><th>Ens</th></tr>
        <tr><td>27-07-2018</td><td>Convocatòria plaça d'oficial</td><td>Procés selectiu</td>
        <td><a href="/documents/1286230/oficial.pdf/123">Convocatòria</a></td><td>personal</td>
        <td>15-08-2018</td><td>42/2018</td><td>No</td><td>4307480001</td><td>Ajuntament</td></tr></table>"""
        rows = parse_archive(html)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Convocatòria plaça d'oficial")
        self.assertEqual(row["fecha_publicacion"], "2018-07-27")
        self.assertEqual(row["fecha_fin"], "2018-08-15")
        self.assertEqual(row["expediente"], "42/2018")
        self.assertEqual(row["adjuntos"][0]["url"], "https://seu-e.cat/documents/1286230/oficial.pdf/123")

    def test_shared_gestio_reader_collects_paginated_notices(self):
        first_id = "10000000-0000-0000-0000-000000000001"
        second_id = "20000000-0000-0000-0000-000000000002"
        base = "https://llorenc.eadministracio.cat/board/"
        first = (
            '<table class="AdvertisementBoardListPanel">' + _row("Bases convocatòria plaça", first_id) + "</table>"
            '<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="results"><![CDATA[' + _row("Aprovació d'ordenança", second_id)
            + ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]>'
            '</component></ajax-response>'
        )
        visited: list[str] = []

        def fake_fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board(base, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(visited, [base, "https://llorenc.eadministracio.cat/next"])
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bases convocatòria plaça", "Aprovació d'ordenança"})

    def test_planning_inventory_retains_document_and_dates(self):
        html = """<table><tr><th>Data aprovació</th><th>Data publicació</th><th>Rang</th>
        <th>Instrument</th><th>Expedient</th><th>Competència</th><th>Tema</th><th>Publicacions</th>
        <th>Enllaç</th><th>Documents</th><th>Més informació</th></tr>
        <tr><td>22-11-2017</td><td>22-01-2018</td><td></td><td></td><td></td><td></td><td></td>
        <td><a href="/documents/plan.pdf/id">Aprovació definitiva de la modificació puntual del POUM</a></td>
        <td></td><td></td><td></td></tr></table>"""
        row = parse_planning(html)[0]
        self.assertEqual(row["fecha_aprob"], "2017-11-22")
        self.assertEqual(row["fecha_publicacion"], "2018-01-22")
        self.assertEqual(row["url_documento"], "https://seu-e.cat/documents/plan.pdf/id")
        self.assertEqual(row["codigo_ine"], "43074")


if __name__ == "__main__":
    unittest.main()
