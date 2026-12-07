from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.navarrete import parse_planning_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, day: int) -> str:
    return f'''<tr><td class="class_name"><a href="https://navarrete.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:8]}</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">0{day}/12/2026</td></tr>'''


class NavarreteAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_documents_and_stable_ids(self) -> None:
        page = '''<a href="/fileadmin/editores/user_upload/Modificacion_PG_NAVARRETE_LAS_HUERTAS_No_4.pdf">Modificación Puntual nº 7 del Plan General Municipal de Navarrete. Reajuste de alineaciones</a>
        <a href="https://example.org/unrelated.pdf">No oficial</a>'''
        one = parse_planning_page(page, "https://www.navarrete.es/ayuntamiento/ayuntamiento/plan-general-municipal")
        two = parse_planning_page(page, "https://www.navarrete.es/ayuntamiento/ayuntamiento/plan-general-municipal")
        self.assertEqual(len(one), 1)
        self.assertEqual(one[0]["id"], two[0]["id"])
        self.assertTrue(one[0]["url_documento"].startswith("https://www.navarrete.es/"))
        self.assertIsNone(one[0]["fecha_publicacion"])

    def test_reader_collects_non_urbanism_notice_across_pages(self) -> None:
        board = "https://navarrete.sedelectronica.es/board/"
        first = '<table>' + _row("88acb7a3-c8b7-459e-9ed8-86ddde6bc814", "Baja de padrón", "Anuncios", 4) + '</table>'
        first += '''<a class="more_results" href="#" onclick="wicketAjaxGet('../?x=next',null,null);return false;">Mostrar más</a>'''
        second = '<table>' + _row("01457e30-fca3-41bd-8254-4872a9b0feb3", "Listado", "Elecciones", 3) + '</table>'
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Elecciones"})
        self.assertIn("Listado", {row["titulo"] for row in result.anuncios})


if __name__ == "__main__":
    unittest.main()
