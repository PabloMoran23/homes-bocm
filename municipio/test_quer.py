"""Deterministic tests for Quer notice-board configuration and shared paging."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.quer import QuerAyuntamientoAdapter
from municipio.gestiona_board import BoardResult, read_board


def _row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">' + title + '</a></td>'
        '<td class="class_dateFrom">' + date + '</td></tr>'
    )


class QuerAdapterTests(unittest.TestCase):
    def test_adapter_uses_quer_gestiona_board(self):
        adapter = QuerAyuntamientoAdapter("quer")
        self.assertEqual(adapter.base_url, "https://quer.sedelectronica.es")

    def test_non_urbanism_notice_is_preserved(self):
        html = """<table><tr><td class="class_name"><a href="/preview-document/11111111-1111-4111-8111-111111111111">Convocatoria de sesión de Pleno</a></td>
        <td class="class_folderCode">PL/2026/12</td><td class="class_folderName">Sesiones de órganos colegiados</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Convocatoria del Pleno municipal.</td>
        <td class="class_dateFrom">02/12/2026</td></tr></table>"""
        from municipio.gestiona_board import parse_rows
        rows = parse_rows(html, "https://quer.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de sesión de Pleno")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["procedimiento"], "Sesiones de órganos colegiados")
        self.assertEqual(rows[0]["url"], "https://quer.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_additional_page(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Anuncio inicial", "01/12/2026") + '</table>'
            '<div id="pager"><a class="more_results" onclick="wicketAjaxGet(\'/next\', null)">Mostrar más</a></div>'
        )
        second = '<ajax-response><component id="items"><![CDATA[' + _row(
            "22222222-2222-4222-8222-222222222222", "Bolsa de empleo", "02/12/2026"
        ) + ']]></component></ajax-response>'
        responses = iter((first, second))
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(
            "https://quer.sedelectronica.es/board/", fetch=fake_fetch,
            delay_s=0, sleep=lambda _: None,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Anuncio inicial", "Bolsa de empleo"])

    def test_shared_contract_shape(self):
        result = BoardResult("https://quer.sedelectronica.es/board/", [], 0, False)
        self.assertEqual((result.board_url, result.anuncios, result.clicks, result.truncated),
                         ("https://quer.sedelectronica.es/board/", [], 0, False))


if __name__ == "__main__":
    unittest.main()
