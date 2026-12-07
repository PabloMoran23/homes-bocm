from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.penagos import parse_planning_tree


def _notice(title: str, document_id: str, category: str, date: str) -> str:
    return (
        '<tr class="class_name"><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Publicación oficial</td>'
        f'<td class="class_dateFrom">{date}</td>'
        f'<td><a href="/preview-document/{document_id}">Documento</a></td></tr>'
    )


class PenagosAdapterTests(unittest.TestCase):
    def test_notice_capture_keeps_non_urbanism_category_and_metadata(self):
        page = _notice(
            "Bases de convocatoria de empleo",
            "11111111-1111-4111-8111-111111111111",
            "Empleo Público",
            "18/02/2026",
        )
        rows = parse_rows(page, "https://penagos.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-18")
        self.assertEqual(rows[0]["url"], "https://penagos.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_shared_reader_visits_second_page_and_deduplicates(self):
        first_row = _notice(
            "Convocatoria de pleno", "11111111-1111-4111-8111-111111111111", "Anuncios", "30/11/2026"
        )
        second_row = _notice(
            "Bases de empleo", "22222222-2222-4222-8222-222222222222", "Empleo Público", "18/02/2026"
        )
        first = (
            '<table>' + first_row + '</table>'
            '<div class="more_results" id="more"><span>'
            '<button onclick="wicketAjaxGet(\'/ajax?page=2\')">Más</button></span></div>'
        )
        second = (
            '<ajax-response><component id="more"><![CDATA[' + second_row
            + '<div id="more" style="display:none"></div>]]></component></ajax-response>'
        )
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://penagos.sedelectronica.es/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["categoria"] for row in result.anuncios], ["Anuncios", "Empleo Público"])

    def test_planning_tree_retains_document_and_source_category(self):
        records = parse_planning_tree([
            {
                "id": None,
                "text": "Actual",
                "nodes": [{
                    "id": None,
                    "text": "Modificación Puntual (BOC 14/04/2003)",
                    "nodes": [{"id": 71, "text": "Publicación BOC Aprobación", "nodes": None}],
                }],
            }
        ])
        self.assertEqual(records[0]["id"], "aucan-penagos-file-71")
        self.assertEqual(records[0]["fecha_publicacion"], "2003-04-14")
        self.assertEqual(records[0]["categoria_original"], "Modificación Puntual (BOC 14/04/2003)")
        self.assertEqual(records[0]["url"], "https://aplicacionesweb.cantabria.es/aucan/public/documento/download.do/71")


if __name__ == "__main__":
    unittest.main()
