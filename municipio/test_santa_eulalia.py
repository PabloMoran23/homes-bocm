from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.santa_eulalia import SantaEulaliaAdapter
from municipio.gestiona_board import read_board


def row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Avisos generales</td>'
        '<td class="class_boardCategory">Información</td>'
        '<td class="class_description">Aviso municipal</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class SantaEulaliaBoardTests(unittest.TestCase):
    URL = "https://santaeulaliadelcampo.sedelectronica.es/board/"

    def test_reads_non_urbanism_notice_and_following_page(self) -> None:
        first = (
            '<table id="AdvertisementBoardListPanel">' +
            row("11111111-1111-4111-8111-111111111111", "Aviso de corte de agua", "07/12/2026") +
            '</table><a class="more_results" onclick="wicketAjaxGet(\'/more-1\')">Mostrar más</a>'
        )
        second = (
            '<table>' + row("22222222-2222-4222-8222-222222222222", "Bando municipal", "06/12/2026") +
            '</table>'
        )
        responses = iter([first, second])
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(self.URL, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Aviso de corte de agua")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-07")
        self.assertIn("sedelectronica.es", notice["url"])
        self.assertTrue(all(item["id"] for item in result.anuncios))
        self.assertEqual(requests[1].get_header("Wicket-ajax"), "true")

    def test_adapter_uses_shared_gestiona_reader(self) -> None:
        adapter = SantaEulaliaAdapter("santa-eulalia", config={"request_delay_s": 0})
        self.assertEqual(adapter.read_anuncios.__name__, "read_anuncios")


if __name__ == "__main__":
    unittest.main()
