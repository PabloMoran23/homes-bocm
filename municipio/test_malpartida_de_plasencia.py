import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from municipio.adapters.malpartida_de_plasencia import parse_planning_record
from municipio.gestiona_board import parse_rows, read_board


class MalpartidaPlanningTests(unittest.TestCase):
    def test_registered_plan_and_explicit_dates(self):
        page = """<h1>Plan General Municipal Malpartida de Plasencia</h1>
        <p>Estado Vigente Fecha AD 29/09/2022 Fecha de depósito 25/11/2022
        Fecha de publicación AD 01/12/2022 Nº de depósito CC/056/2022</p>
        <a href="/SITEX/ptofiguras/downloaddocumento/14344">c116anexo.pdf</a>
        <a href="/SITEX/ptofiguras/downloaddocumento/14346">c116mj.pdf</a>
        <a href="/SITEX/ptofiguras/downloaddocumento/14345">c116mi.pdf</a>
        <a href="https://doe.juntaex.es/pdfs/doe/2022/2310o/22AC0088.pdf">Publicación en DOE de la aprobación definitiva</a></p>"""
        [record] = parse_planning_record(page)
        self.assertEqual(record["codigo_ine"], "10116")
        self.assertEqual(record["fecha_publicacion"], "2022-12-01")
        self.assertEqual(len(record["documentos"]), 3)

    def test_rejects_unrelated_or_noncurrent_page(self):
        with self.assertRaises(ValueError):
            parse_planning_record("<h1>Otro municipio</h1>")


class MalpartidaNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept(self):
        html = """<table><tr><td class="class_name">Oferta de empleo</td>
        <td class="class_folderCode">12/2026</td><td class="class_boardCategory">Empleo Público</td>
        <td class="class_description">Convocatoria de una plaza</td>
        <td class="class_dateFrom">17/09/2026</td>
        <a href="https://malpartidadeplasencia.sedelectronica.es/preview-document/12345678-1234-1234-1234-123456789012">documento</a>
        </tr></table>"""
        [notice] = parse_rows(html, "https://malpartidadeplasencia.sedelectronica.es/board/")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-09-17")

    def test_shared_reader_follows_all_pages(self):
        board = "https://example.test/board/"

        def row(doc_id, title):
            return (f'<tr><td class="class_name">{title}</td>'
                    f'<td class="class_folderCode">{doc_id}</td>'
                    f'<a href="https://example.test/preview-document/{doc_id}">documento</a></tr>')

        first = '<table>' + row("11111111-1111-1111-1111-111111111111", "Oferta de empleo") + '</table>' + \
            '<a class="more_results" onclick="wicketAjaxGet(\'/page-two\')">Más</a>'
        second = '<table>' + row("22222222-2222-2222-2222-222222222222", "Bando municipal") + '</table>'
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else '<ajax-response>' + second + '</ajax-response>'

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [board, "https://example.test/page-two"])


if __name__ == "__main__":
    unittest.main()
