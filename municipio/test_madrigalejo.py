import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.madrigalejo import parse_register


BOARD = "https://madrigalejo.sedelectronica.es/board/"


def _row(doc_id, title, category, date):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicación municipal.</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class MadrigalejoNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_official_category_and_date(self):
        html = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Empleo", "06/12/2026")
        record = parse_rows(html, BOARD)[0]
        self.assertEqual(record["categoria"], "Empleo")
        self.assertEqual(record["fecha_publicacion"], "2026-12-06")
        self.assertEqual(record["url"], "https://madrigalejo.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reads_all_pages_and_deduplicates_rows(self):
        first = f'''<table>{_row("11111111-1111-4111-8111-111111111111", "Bando", "Anuncios", "01/12/2026")}</table>
        <button class="more_results" onclick="wicketAjaxGet('../?page=2')">Mostrar más</button>'''
        second = f'''<table>{_row("11111111-1111-4111-8111-111111111111", "Bando", "Anuncios", "01/12/2026")}
        {_row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del presupuesto", "Presupuesto", "02/12/2026")}</table>'''
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.anuncios[1]["categoria"], "Presupuesto")

    def test_planning_register_parser_keeps_current_madrigalejo_entries(self):
        html = '''<table id="registros"><tbody>
        <tr id="figura_35214"><td>CC/010/1999</td><td>08/07/1999</td><td>NNSS</td><td>Madrigalejo</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=35214">Ver</a></td></tr>
        <tr id="figura_35215"><td>CC/011/1999</td><td>08/07/1999</td><td>NNSS</td><td>Otro</td><td>Vigente</td><td><a href="/SITEX/planeamiento?ptofigura=35215">Ver</a></td></tr>
        <tr id="figura_35216"><td>CC/012/1999</td><td>08/07/1999</td><td>NNSS</td><td>Madrigalejo</td><td>No vigente</td><td><a href="/SITEX/planeamiento?ptofigura=35216">Ver</a></td></tr>
        </tbody></table>'''
        entries = parse_register(html)
        self.assertEqual(len(entries), 1)
        self.assertEqual(entries[0]["id"], "35214")
        self.assertEqual(entries[0]["fecha_registro"], "1999-07-08")
        self.assertEqual(entries[0]["url"], "https://sitex.juntaex.es/SITEX/ptofiguras/viewsigcat/35214")


if __name__ == "__main__":
    unittest.main()
