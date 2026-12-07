from __future__ import annotations

import unittest

from municipio.adapters.el_carpio_de_tajo import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str, published: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://carpio.sedelectronica.es/preview-document/{document_id}">{title}</a></td>
      <td class="class_folderCode">EXP-2026</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicación municipal</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class ElCarpioDeTajoTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_plan_link(self):
        html = '''<a href="https://www.coaatietoledo.org/normativaurbanisticajulio2005/#POM">
          PLAN DE ORDENACIÓN MUNICIPAL DE EL CARPIO DE TAJO
        </a>'''
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "45037")
        self.assertEqual(rows[0]["url"], "https://www.coaatietoledo.org/normativaurbanisticajulio2005/#POM")
        self.assertFalse(rows[0]["publication_ready"])

    def test_all_categories_and_multiple_gestiona_pages_are_read(self):
        first = '''<table><tbody>
          ROW1
        </tbody></table>
        <a class="more_results" onclick="wicketAjaxGet('/next-page', null)">Más publicaciones</a>'''.replace(
            "ROW1",
            _row("11111111-1111-4111-8111-111111111111", "Resolución de personal", "Empleo Público", "06/06/2026"),
        )
        second = "<table><tbody>" + _row(
            "22222222-2222-4222-8222-222222222222", "Aviso municipal", "Anuncios", "07/06/2026"
        ) + "</tbody></table>"
        pages = [first, second]

        def fake_fetch(request):
            return pages.pop(0)

        result = read_board(
            "https://carpio.sedelectronica.es/board/",
            delay_s=0,
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-06-06")
        self.assertEqual(result.anuncios[1]["categoria"], "Anuncios")


if __name__ == "__main__":
    unittest.main()
