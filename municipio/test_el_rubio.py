import unittest

from municipio.adapters.el_rubio import PLANNING_URL, parse_planning_inventory
from municipio.gestiona_board import read_board


class ElRubioPlanningTests(unittest.TestCase):
    def test_planning_inventory_keeps_all_official_document_links_without_invented_dates(self):
        page = '''<html><body><a href="/export/sites/elrubio/.galleries/documentos-PGOU/plan.pdf">Memoria del PGOU</a>
        <a href="/export/sites/elrubio/.galleries/documentos-PGOU/normas.pdf">Normas urbanísticas</a></body></html>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual([row["titulo"] for row in rows], ["Memoria del PGOU", "Normas urbanísticas"])
        self.assertTrue(all("fecha" not in key for row in rows for key in row))
        self.assertTrue(all(row["url"].startswith("https://www.elrubio.es/") for row in rows))

    def test_rejects_non_municipal_inventory_host(self):
        with self.assertRaises(ValueError):
            parse_planning_inventory('<a href="/export/sites/elrubio/.galleries/documentos-PGOU/a.pdf">A</a>', "https://example.org/")


class ElRubioNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_across_multiple_pages(self):
        first = '''<table><tr><td class="class_name">Aprobación inicial del presupuesto</td>
        <td class="class_folderCode">758/2026</td><td class="class_folderName">Elaboración del Presupuesto</td>
        <td class="class_boardCategory">Presupuesto</td><td class="class_dateFrom">09/11/2026</td></tr></table>
        <a class="more_results" onclick="wicketAjaxGet('/board/next')">Más</a>'''
        second = '''<table><tr><td class="class_name">Acta del tribunal monitor deportivo</td>
        <td class="class_folderCode">701/2026</td><td class="class_folderName">Contrataciones</td>
        <td class="class_boardCategory">Empleo Público</td><td class="class_description">Propuesta de contratación</td>
        <td class="class_dateFrom">30/11/2026</td></tr></table>'''
        pages = [first, second]

        def fake_fetch(request):
            return pages.pop(0)

        result = read_board(PLANNING_URL.replace("www.elrubio.es/es/ayuntamiento/pgou-2016-00001/", "elrubio.sedelectronica.es/board/"),
                            fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"].startswith("Acta"))
        self.assertEqual(employment["categoria"], "Empleo Público")
        self.assertEqual(employment["fecha_publicacion"], "2026-11-30")


if __name__ == "__main__":
    unittest.main()
