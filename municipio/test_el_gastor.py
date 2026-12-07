from __future__ import annotations

import unittest

from municipio.adapters.el_gastor import PLANNING_URL, parse_planning_documents
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="https://elgastor.sedelectronica.es/preview-document/'
        f'{doc_id}">{title}</a></td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Aviso público</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class ElGastorAdapterTests(unittest.TestCase):
    def test_notice_capture_keeps_non_urbanism_rows(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Convocatoria empleo público", "Anuncios", "03/02/2026")
        records = parse_rows(page, "https://elgastor.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria empleo público")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-02-03")

    def test_shared_reader_visits_second_page(self):
        board = "https://elgastor.sedelectronica.es/board/"
        first = (
            '<table class="AdvertisementBoardListPanel"><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Aviso", "Anuncios", "03/02/2026")
            + '</tbody></table><a class="more_results" onclick="wicketAjaxGet(\'../?page-token=2\')">Más</a>'
        )
        second_row = _row("22222222-2222-4222-8222-222222222222", "Pliego de contratación", "Anuncios", "04/02/2026")
        response = '<ajax-response><component id="id11"><![CDATA[' + second_row + ']]></component></ajax-response>'
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else response

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("page-token=2", calls[1])

    def test_planning_parser_accepts_only_el_gastor_official_pdf_documents(self):
        page = '''<a href="/export/sites/default/asistencia-a-municipios/asistencia-tecnica/planeamiento-urbanistico/ayuntamientos/el-gastor/documentos/EGpbom_Avance.pdf">Documento completo</a>
        <a href="https://example.org/other.pdf">Documento completo</a>'''
        records = parse_planning_documents(page, PLANNING_URL)
        self.assertEqual(len(records), 1)
        self.assertIn("EGpbom_Avance", records[0]["titulo"])
        self.assertTrue(records[0]["url"].startswith("https://www.dipucadiz.es/"))


if __name__ == "__main__":
    unittest.main()
