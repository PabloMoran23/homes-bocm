import unittest

from municipio.adapters.ayala import _has_next_page, parse_board_page, parse_planning_page


def result_entry(doc_id, reference, title, published, end, category, procedure, attachments=""):
    return f"""listaJS[j] = ['{doc_id}', '{reference}', '', '', '{title}', '', '{published}', '{end}', '', '{category}', '{procedure}', '{reference}', ''];
                dHtml += "{attachments}";
"""


class AyalaParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_metadata(self):
        page = result_entry(
            "78", "856/2023", "PROCESO SELECTIVO DE UNA PLAZA DE ADMINISTRATIVO/A",
            "03/12/2026 11:42", "23/12/2026 11:42", "TAG", "2023/3/S02.04.02.02",
            '<div><a onclick="verDoc(250456);">Publicación</a></div>',
        )
        [notice] = parse_board_page(page)
        self.assertEqual(notice["id"], "ayala-experta-78")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["fecha_fin"], "2026-12-23")
        self.assertEqual(notice["categoria"], "TAG")
        self.assertEqual(notice["procedimiento"], "2023/3/S02.04.02.02")
        self.assertIn("idDoc=250456", notice["adjuntos"][0]["url"])

    def test_parses_all_records_returned_together_without_category_filtering(self):
        page = result_entry("78", "856/2023", "PLAZA ADMINISTRATIVO", "03/12/2026 11:42", "", "TAG", "EXP-1")
        page += result_entry("27", "Expte. 2024/1", "ACTIVIDAD ASERRADERO EN MURGA", "01/07/2025 12:22", "", "URBANISMO", "EXP-2")
        records = parse_board_page(page)
        self.assertEqual([r["id"] for r in records], ["ayala-experta-78", "ayala-experta-27"])
        self.assertEqual([r["categoria"] for r in records], ["TAG", "URBANISMO"])

    def test_detects_a_next_page_if_the_source_adds_pagination(self):
        self.assertTrue(_has_next_page('<a href="?page=2">Siguiente página</a>'))
        self.assertFalse(_has_next_page("<div class='resultados'>7 anuncios</div>"))

    def test_planning_inventory_associates_documents_to_each_project(self):
        page = """<p><strong>Instrumentos de ordenación:</strong></p><ul>
        <li>Plan especial al sitio de Tuba<ul><li><a href="https://files.example/plan.pdf">Plan</a></li></ul></li>
        <li>Modificación de NNSS<ul><li><a href="https://files.example/nnss.pdf">Documento</a></li></ul></li>
        </ul>"""
        records = parse_planning_page(page)
        self.assertEqual(len(records), 2)
        self.assertTrue(records[0]["documentos"][0]["url"].endswith("plan.pdf"))


if __name__ == "__main__":
    unittest.main()
