"""Deterministic tests for Monterroso's verified feeds."""
from __future__ import annotations

import unittest

from municipio.adapters.monterroso import PLANNING_URL, parse_planning_inventory
from municipio.gestiona_board import read_board


class MonterrosoPlanningTests(unittest.TestCase):
    def test_extracts_only_monterroso_plan_and_explicit_approval_date(self):
        html = """
        <table id="inventoryTableSortable"><tbody>
          <tr><td>27031</td><td>Monterroso Outro</td><td>Plan xeral</td><td>2000-01-02</td><td>Estado</td><td></td></tr>
          <tr><td>27032</td><td>Monterroso</td><td>Normas subsidiarias de planeamento</td><td>1996-11-27</td><td>Planeamento xeral non adaptado á LOUG</td><td><a href="inventario.php?inv=1&amp;idconcello=27032">Ir</a></td></tr>
        </tbody></table>
        """
        [record] = parse_planning_inventory(html)
        self.assertEqual(record["codigo_ine"], "27032")
        self.assertEqual(record["fecha_aprob"], "1996-11-27")
        self.assertEqual(record["url"], PLANNING_URL)
        self.assertIsNone(record["geometry"])


class GestionaPaginationTests(unittest.TestCase):
    def test_reads_all_pages_and_retains_non_urbanism_notice_metadata(self):
        board = "https://monterroso.sedelectronica.gal/board"
        first = '''<table><tr><td class="class_name"><a href="/preview-document/11111111-1111-4111-8111-111111111111">Anuncio urbano</a></td>
        <td class="class_folderCode">1/2026</td><td class="class_folderName">Urbanismo</td>
        <td class="class_boardCategory">Planeamiento</td><td class="class_description">Aviso urbano</td>
        <td class="class_dateFrom">01/01/2026</td></tr></table>
        <a class="more_results" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name"><a href="/preview-document/22222222-2222-4222-8222-222222222222">Aviso electoral</a></td>
        <td class="class_folderCode">9/2026</td><td class="class_folderName">Eleccións</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Información del censo</td>
        <td class="class_dateFrom">18/09/2026</td></tr></table>'''
        pages = [first, second]

        def fake_fetch(_request):
            return pages.pop(0)

        result = read_board(board, fetch=fake_fetch, delay_s=0, sleep=lambda _delay: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        notices = {row["titulo"]: row for row in result.anuncios}
        non_urbanism = notices["Aviso electoral"]
        self.assertEqual(non_urbanism["procedimiento"], "Eleccións")
        self.assertEqual(non_urbanism["categoria"], "Anuncios")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-09-18")


if __name__ == "__main__":
    unittest.main()
