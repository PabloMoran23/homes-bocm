"""Deterministic tests for Monteagudo's public notice board reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://monteagudo.sedelectronica.es/board/"


def row(doc_id: str, title: str, procedure: str, category: str, description: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="https://monteagudo.sedelectronica.es/preview-document/{doc_id}">{title}</a>'
        '</td><td class="class_folderCode">23/2026</td>'
        f'<td class="class_folderName">{procedure}</td>'
        f'<td class="class_boardCategory">{category}</td>'
        f'<td class="class_description">{description}</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class MonteagudoNoticeBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self):
        page = row(
            "f6bfccf1-2d14-41ce-bfed-f4aa4d76444d",
            "Notificación actos procedimiento ejecutivo nº E173000000182026",
            "Recaudación en Vía de Apremio",
            "Anuncios",
            "Notificación actos procedimiento ejecutivo",
            "02/12/2026",
        )
        [notice] = parse_rows(page, BOARD)
        self.assertIn("Notificación", notice["titulo"])
        self.assertEqual("Anuncios", notice["categoria"])
        self.assertEqual("Recaudación en Vía de Apremio", notice["procedimiento"])
        self.assertEqual("2026-12-02", notice["fecha_publicacion"])
        self.assertEqual(
            "https://monteagudo.sedelectronica.es/preview-document/f6bfccf1-2d14-41ce-bfed-f4aa4d76444d",
            notice["url"],
        )
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reads_more_results_and_unions_all_pages(self):
        first_id = "f6bfccf1-2d14-41ce-bfed-f4aa4d76444d"
        second_id = "2e5a89d7-61c0-4bfc-91ec-f3f8721e16a2"
        pages = {
            BOARD: (
                '<html><table>'
                + row(first_id, "Bando de tráfico", "Anuncios", "Anuncios", "Aviso", "02/12/2026")
                + '</table><a class="more_results" onclick="wicketAjaxGet(\'/more?page=1\')">Más</a></html>'
            ),
            "https://monteagudo.sedelectronica.es/more?page=1": (
                '<ajax-response>'
                + row(second_id, "Aprobación inicial del presupuesto", "Hacienda", "Anuncios", "Presupuesto", "03/12/2026")
                + '</ajax-response>'
            ),
        }
        requests: list[str] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return pages[request.full_url]

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(1, result.clicks)
        self.assertFalse(result.truncated)
        self.assertEqual(2, len(result.anuncios))
        self.assertEqual([BOARD, "https://monteagudo.sedelectronica.es/more?page=1"], requests)
        self.assertEqual(
            {"Bando de tráfico", "Aprobación inicial del presupuesto"},
            {notice["titulo"] for notice in result.anuncios},
        )


if __name__ == "__main__":
    unittest.main()
