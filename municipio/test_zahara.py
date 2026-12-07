"""Deterministic parser contract tests for Zahara's Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://zahara.sedelectronica.es/board/"


def row(title: str, folder: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + folder + '</td>'
        '<td class="class_boardCategory">' + category + '</td></tr>'
    )


class ZaharaGestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_from_second_page(self):
        first = (
            '<table id="AdvertisementBoardListPanel">'
            + row("Aprobación de planeamiento", "URB-1", "Urbanismo")
            + '</table><a id="pager" class="more_results" '
            'href="#" onclick="wicketAjaxGet(\'/next?page=1\')">Más</a>'
        )
        second = '<ajax-response>' + row("Aviso de corte de agua", "SERV-2", "Avisos") + '</ajax-response>'
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], [
            "Aprobación de planeamiento", "Aviso de corte de agua"
        ])
        self.assertEqual(result.anuncios[1]["categoria"], "Avisos")


if __name__ == "__main__":
    unittest.main()
