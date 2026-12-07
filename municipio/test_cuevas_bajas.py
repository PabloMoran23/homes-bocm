from __future__ import annotations

import unittest

from municipio.adapters.cuevas_bajas import PLANNING_URL, PLANNING_URLS, parse_planning_record
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://cuevasbajas.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Padrón</td>
    <td class="class_boardCategory">Edicto</td><td class="class_description">Aviso público</td>
    <td class="class_dateFrom">05/12/2026</td></tr>'''


class CuevasBajasAdapterTests(unittest.TestCase):
    def test_planning_parser_requires_and_extracts_official_record(self):
        html = '''<label>Actuación:</label><div class="box">PLAN GENERAL DE ORDENACIÓN URBANÍSTICA DE CUEVAS BAJAS</div>
        <label>Fecha de Resolución:</label><div class="box">23/01/2025</div>
        <label>Número de Expediente:</label><div class="box">(EA/MA/36/21)</div>
        <a href="downloadFile/documento">Documento</a>'''
        row = parse_planning_record(html, PLANNING_URL)[0]
        self.assertEqual(row["titulo"], "PLAN GENERAL DE ORDENACIÓN URBANÍSTICA DE CUEVAS BAJAS")
        self.assertEqual(row["fecha_resolucion"], "2025-01-23")
        self.assertEqual(row["expediente"], "(EA/MA/36/21)")
        self.assertEqual(row["url_documento"], "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/downloadFile/documento")
        self.assertEqual(row["codigo_ine"], "29047")

    def test_planning_inventory_has_both_published_decisions(self):
        self.assertEqual(len(PLANNING_URLS), 2)
        self.assertEqual(PLANNING_URLS[-1], PLANNING_URL)
        older = '''<label>Actuación:</label><div class="box">DOCUMENTO DE ALCANCE DEL ESTUDIO AMBIENTAL ESTRATÉGICO DE LA REVISIÓN DEL PLAN GENERAL DE ORDENACIÓN URBANÍSTICA DE CUEVAS BAJAS</div>
        <label>Tipo de Resolución:</label><div class="box">Documento de Alcance del Estudio Ambiental Estratégico (DA)</div>
        <label>Fecha de Resolución:</label><div class="box">08/10/2024</div>
        <label>Número de Expediente:</label><div class="box">EA/MA/36/21</div>
        <a href="/medioambiente/daepu/resolucions/downloadFile/older">Documento</a>'''
        row = parse_planning_record(older, PLANNING_URLS[0])[0]
        self.assertEqual(row["fecha_resolucion"], "2024-10-08")
        self.assertEqual(row["fase"], "Documento de Alcance del Estudio Ambiental Estratégico (DA)")
        self.assertEqual(row["url_documento"], "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/downloadFile/older")

    def test_reader_keeps_non_urbanism_notice_and_follows_next_page(self):
        board = "https://cuevasbajas.sedelectronica.es/board/"
        first = (_row("00000000-0000-0000-0000-000000000001", "NOTIFICACIÓN BAJA EN EL PADRÓN") +
                 '<div class="more_results" id="more"><a wicketAjaxGet(\'../?next=1\')>Más</a></div>')
        second = '<ajax-response>' + _row("00000000-0000-0000-0000-000000000002", "APROBACIÓN DE ORDENANZA") + '</ajax-response>'
        responses = iter([first, second])
        requests = []

        def fetch(request):
            requests.append(request.full_url)
            return next(responses)

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "NOTIFICACIÓN BAJA EN EL PADRÓN", "APROBACIÓN DE ORDENANZA"
        ])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-05")


if __name__ == "__main__":
    unittest.main()
