from __future__ import annotations

import unittest

from municipio.adapters.as_somozas import parse_plan_inventory
from municipio.gestiona_board import parse_rows, read_board


class AsSomozasAdapterTests(unittest.TestCase):
    def test_planning_inventory_preserves_explicit_dates_and_documents(self):
        rows = [{"id": "22537", "docnome": "PLAN XERAL DE ORDENACIÓN MUNICIPAL", "figura": "Plan Xeral", "fechaaddef": "2006-03-13", "fechabop": "2006-04-07"}]
        details = {"datos_xerais": {"filesroot": "documentos/urbanismo/", "folder": "SOMOZAS"}, "elementos": [{"componentes": [{"pathesperado": "22537normas.pdf", "descripcion": "Normativa"}]}]}
        [record] = parse_plan_inventory(rows, details)
        self.assertEqual(record["id"], "as-somozas-siotu-22537")
        self.assertEqual(record["fecha_aprobacion"], "2006-03-13")
        self.assertEqual(record["fecha_publicacion"], "2006-04-07")
        self.assertEqual(record["documentos"][0]["url"], "https://descargas.xunta.es/documentos/urbanismo/SOMOZAS/documents/22537normas.pdf")
        self.assertNotIn("fecha_dog", record)

    def test_shared_parser_captures_non_urbanism_employment_notice(self):
        html = '''<table><tr><td class="class_name"><a href="https://assomozas.sedelectronica.gal/preview-document/11111111-1111-4111-8111-111111111111">Convocatoria auxiliar administrativo</a></td><td class="class_folderCode">12/2026</td><td class="class_folderName">Emprego público</td><td class="class_boardCategory">Recursos Humanos</td><td class="class_description">Selección de persoal</td><td class="class_dateFrom">02/12/2026</td></tr></table>'''
        [row] = parse_rows(html, "https://assomozas.sedelectronica.gal/board")
        self.assertEqual(row["categoria"], "Recursos Humanos")
        self.assertEqual(row["procedimiento"], "Emprego público")
        self.assertEqual(row["fecha_publicacion"], "2026-12-02")
        self.assertEqual(row["documento_id"], "11111111-1111-4111-8111-111111111111")

    def test_shared_reader_visits_multiple_board_pages(self):
        first = '''<table><tr><td class="class_name"><a href="https://assomozas.sedelectronica.gal/preview-document/11111111-1111-4111-8111-111111111111">Convocatoria auxiliar</a></td></tr></table><a class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name"><a href="https://assomozas.sedelectronica.gal/preview-document/22222222-2222-4222-8222-222222222222">Aprobación de ordenanza</a></td></tr></table>'''
        pages = {"https://assomozas.sedelectronica.gal/board": first, "https://assomozas.sedelectronica.gal/next": second}
        result = read_board(
            "https://assomozas.sedelectronica.gal/board",
            delay_s=0,
            fetch=lambda request: pages[request.full_url],
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
