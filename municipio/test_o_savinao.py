import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.o_savinao import parse_planning_inventory


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EX-1</td><td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class OSavinaoAdapterTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_and_reads_next_page(self):
        board = "https://concellodosavinao.sedelectronica.gal/board/"
        first = '<html><body>board' + _row("00000000-0000-0000-0000-000000000001", "BANDO INSPECCION TECNICA VEHÍCULOS AGRÍCOLAS", "Bandos") + '''
        <div class="more_results"><button onclick="wicketAjaxGet('../?page-token=2')">Mostrar más</button></div></body></html>'''
        second = '<html><body>' + _row("00000000-0000-0000-0000-000000000002", "ANUNCIO COBRO ESCOLA INFANTIL", "Anuncios") + '</body></html>'
        urls = []

        def fetch(request):
            urls.append(request.full_url)
            return first if len(urls) == 1 else second

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(urls), 2)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "BANDO INSPECCION TECNICA VEHÍCULOS AGRÍCOLAS", "ANUNCIO COBRO ESCOLA INFANTIL"
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Bandos")

    def test_planning_inventory_uses_only_verified_date_and_source_links(self):
        page = '''<table><tr><td>27058</td><td>Saviñao, O</td><td>Normas subsidiarias de planeamiento</td>
        <td>1983-12-16</td><td>Planeamiento general no adaptado a la LOUG</td>
        <td><a title="Ir a inventario" href="inventario.php?inv=1&amp;idconcello=27058">ver</a></td></tr></table>'''
        row = parse_planning_inventory(page)[0]
        self.assertEqual(row["codigo_ine"], "27058")
        self.assertEqual(row["fecha_aprob"], "1983-12-16")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["url_documento"], "https://siotuga.xunta.gal/siotuga/inventario.php?inv=1&idconcello=27058")


if __name__ == "__main__":
    unittest.main()
