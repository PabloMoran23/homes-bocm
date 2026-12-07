from __future__ import annotations

import unittest
from urllib.parse import urlparse

from municipio.adapters.toen import PXOM_URL, parse_inventory
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedemento Xenérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<td><a href="/preview-document/' + document_id + '">Documento</a></td></tr>'
    )


class ToenPlanningParserTests(unittest.TestCase):
    def test_extracts_only_official_pxom_documents(self) -> None:
        markup = """
        <h4>Normativa PXOM</h4>
        <table><tr><td class="menus">NORMAS 1. NORMAS URBANÍSTICAS GENERALES</td></tr>
        <tr><td><a href="https://toen.gal/archivos/adj_700_NORMAS1.pdf">Descargar</a></td></tr></table>
        <table><tr><td class="menus">Plano PXOM – ZONA 1</td></tr>
        <tr><td><a href="http://toen.es/archivos/adj_673_5001.pdf">Descargar</a></td></tr></table>
        <a href="https://example.test/unrelated.pdf">Descargar</a>
        """
        [record] = parse_inventory(markup)
        self.assertEqual(record["codigo_ine"], "32081")
        self.assertEqual(record["fecha_aprob"], "2003-06-30")
        self.assertEqual(record["url"], PXOM_URL)
        self.assertEqual([doc["titulo"] for doc in record["documentos"]], [
            "NORMAS 1. NORMAS URBANÍSTICAS GENERALES", "Plano PXOM – ZONA 1"
        ])
        self.assertTrue(all(urlparse(doc["url"]).scheme == "https" for doc in record["documentos"]))


class ToenGestionaPaginationTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_across_pages(self) -> None:
        board_url = "https://concellodetoen.sedelectronica.es/board/"
        page_one = (
            '<div id="results">' + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de emprego") +
            '</div><a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Mostrar más</a>'
        )
        page_two = '<div id="results">' + _row(
            "22222222-2222-4222-8222-222222222222",
            "Aprobación inicial del presupuesto municipal 2027",
            "Orzamento",
        ) + "</div>"
        requested: list[str] = []

        def fake_fetch(request):
            requested.append(request.full_url)
            return page_one if len(requested) == 1 else page_two

        result = read_board(board_url, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Orzamento", [item["categoria"] for item in result.anuncios])
        self.assertTrue(any("presupuesto" in item["titulo"].lower() for item in result.anuncios))
        self.assertTrue(all(item["url"].startswith("https://concellodetoen.sedelectronica.es/")
                            for item in result.anuncios))


if __name__ == "__main__":
    unittest.main()
