from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://valldalba.sedelectronica.es/board/"


def notice(title: str, document_id: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-2026/01</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción pública</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td class="class_endDate">05/01/2027</td>'
        '<td><a href="/preview-document/' + document_id + '">Documento</a></td></tr>'
    )


class VallDAlbaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_next_page(self):
        first_id = "9c72553c-39b0-40e8-8082-000000000001"
        second_id = "9c72553c-39b0-40e8-8082-000000000002"
        first = (
            "<table>" + notice("Convocatoria de empleo público", first_id,
                                 "Empleo", "02/12/2026") + "</table>"
            '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Más</a>'
        )
        second = "<table>" + notice("Aprobación de ordenanza", second_id,
                                    "Normativa", "03/12/2026") + "</table>"
        requests: list[str] = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if "empleo" in row["titulo"].lower())
        self.assertEqual(employment["categoria"], "Empleo")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertEqual(employment["fecha_fin"], "2027-01-05")
        self.assertEqual(employment["expediente"], "EXP-2026/01")
        self.assertTrue(employment["url"].startswith("https://valldalba.sedelectronica.es/preview-document/"))


if __name__ == "__main__":
    unittest.main()
