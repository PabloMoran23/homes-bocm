import unittest

from municipio.adapters.villarejo_de_orbigo import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(title, expediente, category, day, doc_id):
    return f'''<tr><td class="class_name">{title}</td>
      <td class="class_folderCode">{expediente}</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descripción de {title}</td>
      <td class="class_dateFrom">{day}</td>
      <td><a href="https://aytovillarejodeorbigo.sedelectronica.es/preview-document/{doc_id}">Documento</a></td></tr>'''


class GestionaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_second_page(self):
        board = "https://aytovillarejodeorbigo.sedelectronica.es/board/"
        first = f'''<table>{_row("BANDO GRIPE AVIAR", "1868/2026", "Bandos", "04/12/2026", "11111111-1111-4111-8111-111111111111")}
          </table><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = f'''<ajax-response><component id="items"><![CDATA[
          <table>{_row("ANUNCIO CACERÍA COLECTIVA", "1835/2026", "Anuncios", "01/12/2026", "22222222-2222-4222-8222-222222222222")}</table>
          ]]></component></ajax-response>'''
        pages = iter((first, second))
        result = read_board(board, fetch=lambda request: next(pages), delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertEqual(by_title["BANDO GRIPE AVIAR"]["categoria"], "Bandos")
        self.assertEqual(by_title["BANDO GRIPE AVIAR"]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(by_title["ANUNCIO CACERÍA COLECTIVA"]["categoria"], "Anuncios")


class PlanningInventoryTests(unittest.TestCase):
    def test_parses_municipal_planning_entries_with_explicit_dates(self):
        page = '''<html><body><h1>VILLAREJO DE ÓRBIGO Código INE: 24223</h1>
        <table><tr><th>Libro</th><th>Instrumento</th><th>Fecha de publicación</th>
        <th>Fecha de acuerdo</th><th>Título</th></tr>
        <tr><td>PU</td><td>ED</td><td>05/08/2026</td><td>01/07/2026</td>
        <td>ESTUDIO DE DETALLE</td><td><a href="/PlanPublica/openDocuIndice.do?cDocId=123">ver</a></td></tr>
        </table></body></html>'''
        records = parse_planning_inventory(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["fecha_publicacion"], "2026-08-05")
        self.assertEqual(records[0]["fecha_acuerdo"], "2026-07-01")
        self.assertTrue(records[0]["documentos"][0].endswith("cDocId=123"))


if __name__ == "__main__":
    unittest.main()
