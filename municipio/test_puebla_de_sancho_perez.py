"""Deterministic tests for the official Puebla de Sancho Pérez notice board."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://puebladesanchoperez.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "General") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/board/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class GestionaReaderTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_filtering(self):
        page = '<table>' + row("11111111-1111-1111-1111-111111111111", "Oferta de empleo") + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Oferta de empleo")
        self.assertFalse(result.truncated)

    def test_follows_show_more_and_returns_union(self):
        first = (
            '<table>' + row("11111111-1111-1111-1111-111111111111", "Oferta de empleo") + '</table>'
            '<a class="more_results" href="/board/?wicket:interface=next" '
            'onclick="wicketAjaxGet(\'/board/?wicket:interface=next\', function() {}, function() {});">Mostrar más</a>'
        )
        second = '<ajax-response>' + row("22222222-2222-2222-2222-222222222222", "Ordenanza") + '</ajax-response>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual({notice["titulo"] for notice in result.anuncios}, {"Oferta de empleo", "Ordenanza"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
