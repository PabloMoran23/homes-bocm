from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.benferri import parse_project_detail, parse_registry_links


BOARD_URL = "https://benferri.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">12/2026</td>
    <td class="class_folderName">Procedimiento de prueba</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class GestionaPaginationTests(unittest.TestCase):
    def test_reads_both_pages_and_includes_non_urbanism_notice(self):
        initial = f'''<table>{_row('11111111-1111-4111-8111-111111111111', 'Bando de vacunación', 'Avisos', '03/11/2026')}</table>
        <div id="pager"><a class="more_results" onclick="wicketAjaxGet('/next?page=1')">Mostrar más</a></div>'''
        second = f'''<ajax-response><component id="results"><![CDATA[
        <table>{_row('22222222-2222-4222-8222-222222222222', 'Modificación del planeamiento', 'Urbanismo', '04/11/2026')}</table>
        ]]></component></ajax-response>'''
        responses = {
            BOARD_URL: initial,
            "https://benferri.sedelectronica.es/next?page=1": second,
        }
        fetched = []

        def fetch(request):
            fetched.append(request.full_url)
            return responses[request.full_url]

        result = read_board(BOARD_URL, fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["categoria"], "Avisos")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-03")
        self.assertIn("Bando de vacunación", [row["titulo"] for row in result.anuncios])
        self.assertEqual(len(fetched), 2)


class BenferriPlanningFeedTests(unittest.TestCase):
    def test_registry_detail_preserves_explicit_project_metadata(self):
        listing = '''<article><h2>Programas registrados</h2>
        <a href="https://www.benferri.es/agrupacion-de-interes-urbanistico-plan-parcial-altos-del-pino/">PLAN PARCIAL ALTOS DEL PINO</a>
        </article>'''
        pages = parse_registry_links(listing)
        self.assertEqual(len(pages), 1)
        html = '''<article><h1>Agrupación de interés urbanístico Plan Parcial Altos del Pino.</h1>
        <div class="entry-content">Número de registro. 01/2024
        Objeto de la agrupación o entidad, con indicación del instrumento del planeamiento o ámbito a que circunscriben sus finalidades.
        Colaborar y contribuir en las actuaciones necesarias para la total urbanización del Sector Altos del Pino
        Fecha de Constitución. Escritura pública. Fecha de Inscripción. 17/06/2024
        </div></article>'''
        project = parse_project_detail(html, pages[0]["url"])
        self.assertEqual(project["fecha_inscripcion"], "2024-06-17")
        self.assertEqual(project["numero_registro"], "01/2024")
        self.assertIsNone(project["geometry"])
        self.assertEqual(project["codigo_ine"], "03025")

    def test_rejects_empty_or_unrelated_registry(self):
        with self.assertRaises(ValueError):
            parse_registry_links("<article><p>No hay programas</p></article>")
        with self.assertRaises(ValueError):
            parse_project_detail(
                "<article><h1>Obra general</h1><p>Texto sin número de registro</p></article>",
                "https://www.benferri.es/obra/",
            )


if __name__ == "__main__":
    unittest.main()
