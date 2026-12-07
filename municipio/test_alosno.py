import unittest

from municipio.adapters.alosno import parse_pgou_inventory
from municipio.gestiona_board import read_board


class AlosnoAdapterTests(unittest.TestCase):
    def test_pgou_inventory_keeps_official_documents_and_explicit_date(self):
        html = """
        <h1>P.G.O.U</h1>
        <a href="/export/sites/alosno/es/.galleries/areas-tematicas/Urbanismo/pgou/acuerdo/ACUERDO.pdf">Acuerdo de Pleno 25-01-2010</a>
        <a href="/export/sites/alosno/es/.galleries/areas-tematicas/Urbanismo/pgou/planos/OE-01.pdf">OE-01 Ordenación estructural</a>
        <a href="https://other.example/file.pdf">external</a>
        """
        rows = parse_pgou_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_acuerdo"], "2010-01-25")
        self.assertEqual(len(rows[0]["documentos"]), 2)

    def test_notice_capture_includes_non_urbanism_and_follows_next_page(self):
        board = "https://alosno.sedelectronica.es/board/"
        page1 = f'''<table>
        <tr><td class="class_name">Bases bolsa de empleo</td><td class="class_folderCode">EX-1</td>
        <td class="class_folderName">Selecciones de Personal</td><td class="class_boardCategory">Empleo Público</td>
        <td class="class_description">Convocatoria municipal</td><td class="class_dateFrom">02/12/2026</td>
        <td><a href="{board}preview-document/11111111-1111-4111-8111-111111111111">PDF</a></td></tr>
        </table><a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        page2 = '''<table><tr><td class="class_name">Aprobación de presupuesto</td>
        <td class="class_folderCode">EX-2</td><td class="class_folderName">Modificaciones Presupuestarias</td>
        <td class="class_boardCategory">Presupuesto</td><td class="class_description">Presupuesto municipal</td>
        <td class="class_dateFrom">03/12/2026</td>
        <td><a href="https://alosno.sedelectronica.es/preview-document/22222222-2222-4222-8222-222222222222">PDF</a></td></tr></table>'''
        pages = iter((page1, page2))
        result = read_board(board, fetch=lambda request: next(pages), delay_s=0)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["categoria"] for row in result.anuncios], ["Empleo Público", "Presupuesto"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Modificaciones Presupuestarias")


if __name__ == "__main__":
    unittest.main()
