from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.poio import PoioAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, procedure: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="/preview-document/' + doc_id + '">'
        + title
        + '</a></td><td class="class_folderCode">EXP-1</td>'
        + '<td class="class_folderName">' + procedure + '</td>'
        + '<td class="class_boardCategory">' + category + '</td>'
        + '<td class="class_description">' + title + '</td>'
        + '<td class="class_dateFrom">' + date + '</td></tr>'
    )


def _page(row: str, next_url: str | None = None) -> str:
    more = (
        '<a class="more_results" onclick="wicketAjaxGet(\'' + next_url + '\')">Mostrar más</a>'
        if next_url
        else ""
    )
    return '<table class="AdvertisementBoardListPanel">' + row + '</table>' + more


class PoioBoardTests(unittest.TestCase):
    def test_reads_all_pages_and_keeps_non_urbanism_notice(self):
        first = _page(
            _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público", "Emprego", "Selección de persoal", "07/12/2026"),
            "/ajax/page-2",
        )
        second = _page(
            _row("00000000-0000-0000-0000-000000000002", "Ordenanza fiscal", "Normativa", "Información pública", "06/12/2026")
        )
        responses = iter((first, second))
        requests_seen: list[Request] = []

        def fetch(request: Request) -> str:
            requests_seen.append(request)
            return next(responses)

        result = read_board("https://concellopoio.sedelectronica.gal/board/", fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = result.anuncios[0]
        self.assertEqual(employment["titulo"], "Convocatoria de empleo público")
        self.assertEqual(employment["categoria"], "Emprego")
        self.assertEqual(employment["procedimiento"], "Selección de persoal")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-07")
        self.assertEqual(
            employment["url"],
            "https://concellopoio.sedelectronica.gal/preview-document/00000000-0000-0000-0000-000000000001",
        )

    def test_adapter_uses_shared_board_contract(self):
        adapter = PoioAyuntamientoAdapter("poio", {})
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
