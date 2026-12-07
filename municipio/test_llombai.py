"""Deterministic contract tests for Llombai's shared Gestiona board capture."""
import unittest
from urllib.parse import urlparse

from municipio.gestiona_board import read_board

BOARD = "https://llombai.sedelectronica.es/board/"


def row(doc_id, title, category):
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Public notice</td>'
        '<td><a href="/preview-document/' + doc_id + '">View</a></td></tr>'
    )


class LlombaiBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice(self):
        doc = "84d2d39a-e8de-4dc7-900d-216be8a5c1f8"
        page = '<table>' + row(doc, "Convocatoria de empleo público", "Personal") + '</table>'

        class Response:
            def read(self):
                return page.encode()

        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(result.anuncios[0]["categoria"], "Personal")
        self.assertEqual(result.anuncios[0]["url"], "https://llombai.sedelectronica.es/preview-document/" + doc)
        self.assertFalse(result.truncated)

    def test_reads_an_additional_page_and_deduplicates(self):
        first_id = "84d2d39a-e8de-4dc7-900d-216be8a5c1f8"
        second_id = "03ef713c-43ba-432f-ae1a-8c02204b1d05"
        first = (
            '<table>' + row(first_id, "Pleno ordinario", "Òrgans de govern") + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">more</a>'
        )
        second = '<table>' + row(second_id, "Subvenciones municipales", "Subvencions") + '</table>'
        visited = []

        def fetch(request):
            visited.append(urlparse(request.full_url).path)
            return first if len(visited) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(visited, ["/board/", "/next"])
        self.assertEqual({item["documento_id"] for item in result.anuncios}, {first_id, second_id})
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
