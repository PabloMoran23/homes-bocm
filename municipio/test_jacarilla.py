from __future__ import annotations

import unittest
from urllib.parse import urlparse

from municipio.adapters.jacarilla import parse_planning_inventory
from municipio.gestiona_board import read_board


BOARD = "https://jacarilla.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Publicación municipal</td>'
        f'<td class="class_boardCategory">{category}</td>'
        f'<td class="class_description">Descripción de {title}</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class JacarillaNoticeBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_across_pages(self) -> None:
        first_id = "a095c745-c376-4805-9cc3-6e69abb49c95"
        second_id = "81a12569-53be-4e24-885d-8e212172c0b2"
        first_page = (
            "<table>"
            + _row(first_id, "Convocatoria de empleo temporal", "Empleo", "03/12/2026")
            + '</table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/page/2\')">Mostrar más</a>'
        )
        second_page = "<table>" + _row(second_id, "Convocatoria de empleo temporal", "Empleo", "02/12/2026") + "</table>"
        visited: list[str] = []

        def fetch(request):
            visited.append(request.full_url)
            return first_page if request.full_url == BOARD else second_page

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 2)
        employment = next(row for row in result.anuncios if row["documento_id"] == first_id)
        self.assertEqual(employment["categoria"], "Empleo")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-03")
        self.assertEqual(employment["url"], f"https://jacarilla.sedelectronica.es/preview-document/{first_id}")


class JacarillaPlanningTests(unittest.TestCase):
    def test_inventory_preserves_named_instruments_and_document_links(self) -> None:
        source = "https://www.jacarilla.es/el-ayuntamiento/urbanismo/"
        body = """
        <h1>Urbanismo</h1>
        <a href="/wp-content/uploads/2012/07/ANEXO-PARTICIPACION-PUBLICA.pdf">ENCUESTA DEL PLAN DE PARTICIPACIÓN PÚBLICA DEL ESTUDIO DE INTEGRACIÓN PAISAJISTICA MODIFICACIÓN PUNTUAL Nº1 DE JACARILLA</a>
        <a href="/wp-content/uploads/2012/07/PLAN-GENERAL-DE-JACARILLA-Normas-Urbanisticas1.pdf">PLAN GENERAL DE JACARILLA Normas Urbanísticas</a>
        <a href="/wp-content/uploads/2012/07/OE-1.pdf">OE-1</a>
        <a href="http:/wp-content/uploads/2012/07/OP-4A.pdf">OP-4A</a>
        <a href="https://other.example/irrelevant.pdf">Documento ajeno</a>
        """
        records = parse_planning_inventory(body, source)
        self.assertEqual(len(records), 2)
        plan = next(record for record in records if record["titulo"] == "Plan General de Jacarilla")
        self.assertEqual(len(plan["documentos"]), 3)
        self.assertTrue(all(urlparse(doc["url"]).hostname == "www.jacarilla.es" for doc in plan["documentos"]))
        self.assertIn("https://www.jacarilla.es/wp-content/uploads/2012/07/OP-4A.pdf", {doc["url"] for doc in plan["documentos"]})
        self.assertTrue(all(record["fecha"] is None for record in records))

    def test_inventory_rejects_missing_verified_plan(self) -> None:
        with self.assertRaises(ValueError):
            parse_planning_inventory('<a href="/only.pdf">Another file</a>')


if __name__ == "__main__":
    unittest.main()
