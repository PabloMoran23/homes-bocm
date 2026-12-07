"""Deterministic contract tests for the Ocaña shared Gestiona board capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, procedure: str = "", description: str = "") -> str:
    cells = (
        f'<td class="class_name">{title}</td>'
        f'<td class="class_folderName">{procedure}</td>'
        f'<td class="class_description">{description}</td>'
    )
    return (
        '<tr class="class_name"><td class="class_name">' + title +
        f'</td><td class="class_folderName">{procedure}</td>'
        f'<td class="class_description">{description}</td>'
        f'<td><a href="/preview-document/{doc_id}">PDF</a></td></tr>'
    )


class OcanaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        doc_id = "11111111-1111-4111-8111-111111111111"
        page = (
            '<table><tbody>' + _row(doc_id, "Bando de corte de agua", "Servicios", "Aviso vecinal") +
            '</tbody></table>'
        )
        result = read_board(
            "https://ocana.sedelectronica.es/board/",
            fetch=lambda request: page,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Bando de corte de agua")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Servicios")
        self.assertEqual(result.anuncios[0]["descripcion"], "Aviso vecinal")

    def test_reads_multiple_pages(self):
        first_id = "22222222-2222-4222-8222-222222222222"
        second_id = "33333333-3333-4333-8333-333333333333"
        first = (
            '<table><tbody>' + _row(first_id, "Anuncio de empleo", "Personal") +
            '</tbody></table><a id="more" class="more_results" '
            'href="#" onclick="wicketAjaxGet(\'/board/page2\')">Más</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA[' +
            '<table><tbody>' + _row(second_id, "Bando de fiestas", "Festejos") +
            '</tbody></table>' +
            ']]></component><component id="more"><![CDATA['
            '<div id="more" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(
            "https://ocana.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            {item["titulo"] for item in result.anuncios},
            {"Anuncio de empleo", "Bando de fiestas"},
        )


if __name__ == "__main__":
    unittest.main()
