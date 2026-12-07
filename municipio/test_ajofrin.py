"""Deterministic tests for Ajofrín sources and the shared Gestiona reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.ajofrin import POM_URL, parse_pom_page
from municipio.gestiona_board import read_board


class AjofrinPlanningTests(unittest.TestCase):
    def test_pom_parser_keeps_approved_year_and_pdfs(self):
        page = """
        <html><body><h1>POM</h1>
        <p>El Plan de Ordenación Municipal de Ajofrín fue aprobado en 2014.</p>
        <a href="https://ajofrin.es/wp-content/uploads/2022/06/Normativa2014.pdf">Descargar PDF</a>
        <a href="https://ajofrin.es/wp-content/uploads/2022/06/Normativa2014.pdf">Documento duplicado</a>
        <a href="https://example.test/no.pdf">External</a>
        </body></html>
        """
        record = parse_pom_page(page)
        self.assertEqual(record["codigo_ine"], "45001")
        self.assertIsNone(record["fecha_aprob"])
        self.assertEqual(record["fecha_aprobacion_texto"], "2014")
        self.assertEqual(len(record["documentos"]), 1)
        self.assertEqual(record["documentos"][0]["url"], "https://ajofrin.es/wp-content/uploads/2022/06/Normativa2014.pdf")

    def test_pom_parser_rejects_unverified_page(self):
        with self.assertRaises(ValueError):
            parse_pom_page("<html><body>Contenido cambiado</body></html>")


class GestionaPaginationTests(unittest.TestCase):
    @staticmethod
    def row(title: str, document_id: str) -> str:
        return (
            '<tr class="class_name"><td class="class_name">' + title + "</td>"
            '<td class="class_folderCode">EXP</td>'
            '<td class="class_folderName">Elecciones</td>'
            '<td class="class_boardCategory">Anuncios</td>'
            '<td class="class_description">Aviso municipal</td>'
            '<td class="class_dateFrom">03/12/2026</td>'
            '<td><a href="/preview-document/' + document_id + '">ver</a></td></tr>'
        )

    def test_shared_reader_follows_next_page(self):
        board_url = "https://ajofrin.sedelectronica.es/board/"
        first = (
            '<table class="AdvertisementBoardListPanel">' + self.row("CERE municipal", "00000000-0000-0000-0000-000000000001")
            + '</table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/next?page=2\')">Más</a>'
        )
        second = '<table>' + self.row("Bando municipal", "00000000-0000-0000-0000-000000000002") + "</table>"
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(board_url, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["CERE municipal", "Bando municipal"])
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["procedimiento"], "Elecciones")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [board_url, "https://ajofrin.sedelectronica.es/next?page=2"])


if __name__ == "__main__":
    unittest.main()
