from __future__ import annotations

import unittest

from municipio.adapters.jerica import parse_projects
from municipio.gestiona_board import parse_rows, read_board


class JericaAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_stable_records_and_documented_dates(self):
        plan = '''<div class="pd-category"><h3>Plan General de Jérica</h3>
          Texto Refundido del Plan General de Jérica, aprobado por el Ayuntamiento Pleno
          en sesión de 28 de julio de 2017.
          <a href="?download=1:acuerdo">Acuerdo</a></div>'''
        ue7 = '''<div class="item-page"><h1>Redelimitación UE 7</h1>
          <a href="/repositorio/documentos/seccion_vivienda_y_urbanismo/UE_7/20210517_Publicaccion_Anuncio_DOGV_17_05_2021.pdf">Publicación anuncio DOGV</a>
          <a href="/repositorio/documentos/seccion_vivienda_y_urbanismo/UE_7/memoria.pdf">Memoria</a></div>'''
        rows = parse_projects(plan, ue7)
        self.assertEqual([row["id"] for row in rows], ["jerica-proy-plan-general", "jerica-proy-ue-7-redelimitacion"])
        self.assertEqual(rows[0]["fecha_aprob"], "2017-07-28")
        self.assertEqual(rows[1]["fecha_publicacion"], "2021-05-17")
        self.assertEqual(len(rows[1]["documentos"]), 2)
        self.assertTrue(all(doc["url"].startswith("https://www.jerica.es/") for row in rows for doc in row["documentos"]))

    def test_non_urbanism_notice_is_preserved_by_shared_board_parser(self):
        html = '''<table><tr><td class="class_name">Presupuesto inicial</td>
        <td class="class_folderCode">229/2025</td><td class="class_folderName">Planificación Presupuestaria</td>
        <td class="class_boardCategory">Presupuesto</td><td class="class_dateFrom">09/06/2025</td>
        <td><a href="https://jerica.sedelectronica.es/preview-document/bee17a97-7f89-494a-bf35-35cdb97d9bd4">documento</a></td></tr></table>'''
        rows = parse_rows(html, "https://jerica.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Presupuesto")
        self.assertEqual(rows[0]["procedimiento"], "Planificación Presupuestaria")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-06-09")

    def test_shared_reader_walks_all_exposed_pages_and_deduplicates(self):
        first = '''<table><tr><td class="class_name">Primero</td>
          <a href="https://jerica.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001">doc</a></tr></table>
          <a class="more_results" id="more" href="/ajax/2" onclick="wicketAjaxGet('/ajax/2')">Más</a>'''
        second = '''<ajax-response><component id="rows"><![CDATA[<table><tr><td class="class_name">Segundo</td>
          <a href="https://jerica.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000002">doc</a></tr></table></component>
          <component id="more"><![CDATA[<div id="more" style="display:none"></div>]]></component></ajax-response>'''
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://jerica.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
