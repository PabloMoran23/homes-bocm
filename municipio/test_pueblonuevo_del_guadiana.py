from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://pueblonuevodelguadiana.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Secretaría</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td class="class_dateTo"></td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class PueblonuevoDelGuadianaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = row("d4b1631d-d730-47cd-97a4-266cc6d754bb", "RESULTADO SELECCION PEON MANTENIMIENTO CENTRO JOVEN", "04/12/2026")
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "RESULTADO SELECCION PEON MANTENIMIENTO CENTRO JOVEN")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")

    def test_reader_follows_all_pages(self):
        doc1, doc2 = "d4b1631d-d730-47cd-97a4-266cc6d754bb", "d5b1631d-d730-47cd-97a4-266cc6d754bc"
        first = '<table>' + row(doc1, "Resultado selección", "04/12/2026") + '</table><a class="more_results" onclick="wicketAjaxGet(\'/page/2\')">Más</a>'
        second = '<table>' + row(doc2, "Aprobación de presupuesto", "03/12/2026") + '</table>'
        responses = iter([first, second])
        requests_seen: list[Request] = []

        def fetch(request: Request) -> str:
            requests_seen.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({r["fecha_publicacion"] for r in result.anuncios}, {"2026-12-04", "2026-12-03"})


if __name__ == "__main__":
    unittest.main()
