"""Deterministic tests for Campillo de Arenas readers."""
import unittest
from urllib.request import Request

from municipio.adapters.campillo_de_arenas import parse_planning_record
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, description: str, procedure: str = "Procedimiento Genérico") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">12/2026</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">{description}</td>
    <td class="class_dateFrom">06/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class CampilloDeArenasTests(unittest.TestCase):
    def test_pagination_keeps_non_urbanism_notices(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table id="table"><tbody>'
            + _row(first_id, "Aprobación inicial del plan", "Aprobación de planeamiento")
            + '</tbody></table><a class="more_results" href="#" onclick="wicketAjaxGet(\'/next?page=1\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _row(second_id, "Corte de suministro por mantenimiento", "Aviso municipal de servicios") + "</tbody></table>"
        pages = {"https://example.test/board/": first, "https://example.test/next?page=1": second}
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return pages[request.full_url]

        result = read_board("https://example.test/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(visited), 2)
        nonurban = next(row for row in result.anuncios if row["documento_id"] == second_id)
        self.assertEqual(nonurban["titulo"], "Corte de suministro por mantenimiento")
        self.assertEqual(nonurban["descripcion"], "Aviso municipal de servicios")
        self.assertEqual(nonurban["fecha_publicacion"], "2026-12-06")

    def test_parse_official_planning_record_and_date(self):
        html = '''<html><body>
        Órgano Tramitador: Consejería de Sostenibilidad y Medio Ambiente
        Actuación: PLAN BÁSICO DE ORDENACIÓN MUNICIPAL DE CAMPILLO DE ARENAS
        Fecha de Resolución: 12/10/2024
        Número de Expediente: (EA/JA/004/2022)
        <table><tr><td>Documento de Alcance del Estudio Ambiental Estratégico (DA)</td>
        <td>12/10/2024</td><td><a href="downloadFile/bf1b6da3-8d3a-11ef-90a3-af4d9c156c5e">Documento</a></td></tr></table>
        </body></html>'''
        row = parse_planning_record(html)[0]
        self.assertEqual(row["fecha_acuerdo"], "2024-10-12")
        self.assertEqual(row["expediente"], "EA/JA/004/2022")
        self.assertEqual(row["documentos"][0]["url"], "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/downloadFile/bf1b6da3-8d3a-11ef-90a3-af4d9c156c5e")


if __name__ == "__main__":
    unittest.main()
