import unittest

from municipio.adapters.arratzua_ubarrundia import (
    BOARD_URL,
    PLANNING_LINK,
    PLANNING_PAGE,
    ArratzuaUbarrundiaAyuntamientoAdapter,
    parse_board_response,
)


def result_page(rows, render_blocks):
    assignments = "".join(f"listaJS[j] = {row}; j++;\n" for row in rows)
    rendered = "".join(
        f'dHtml += "<h6>{title}</h6>";{content}dHtml += "<hr>";\n'
        for title, content in render_blocks
    )
    return (
        '<script>function cargarLista() {' + assignments + rendered
        + 'parent.jQuery("#listaTablon").html(dHtml);}</script>'
    )


class ArratzuaUbarrundiaParserTests(unittest.TestCase):
    def test_reads_non_urbanism_employment_notice_and_documents(self):
        page = result_page(
            ["['159','1704/2026','','','SELECCION DE PERSONAL: CONTRATACION DE DOS PEONES',"
             "'','19/11/2026 14:43','10/12/2026 23:59','Alcaldía','','','2026/658','']"],
            [("SELECCION DE PERSONAL: CONTRATACION DE DOS PEONES",
              'dHtml += "<a onclick=\\\"verDoc(102505);\\\"><i></i> Publicación</a>";')],
        )
        rows = parse_board_response(page, BOARD_URL)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertTrue(row["id"].startswith("arratzua-ubarrundia-edict-"))
        self.assertEqual(row["fecha_publicacion"], "2026-11-19")
        self.assertEqual(row["fecha_fin"], "2026-12-10")
        self.assertEqual(row["categoria"], "Alcaldía")
        self.assertEqual(row["expediente"], "2026/658")
        self.assertEqual(row["adjuntos"][0]["documento_id"], "102505")
        self.assertEqual(row["adjuntos"][0]["titulo"], "Publicación")
        self.assertIn("https://", row["adjuntos"][0]["url"])

    def test_preserves_every_row_from_a_result_set(self):
        page = result_page(
            [
                "['159','1704/2026','','','SELECCION DE PERSONAL',"
                "'','19/11/2026 14:43','10/12/2026 23:59','Alcaldía','','','2026/658','']",
                "['160','1705/2026','','','APROBACION DE ORDENANZA',"
                "'','20/11/2026 10:00','','Alcaldía','','','2026/659','']",
            ],
            [
                ("SELECCION DE PERSONAL", ""),
                ("APROBACION DE ORDENANZA", ""),
            ],
        )
        rows = parse_board_response(page, BOARD_URL)
        self.assertEqual([row["fuente_id"] for row in rows], ["159", "160"])
        self.assertNotEqual(rows[0]["id"], rows[1]["id"])
        self.assertIsNone(rows[1]["fecha_fin"])

    def test_parses_the_official_municipal_pgou_link(self):
        page = f'''<section class="documents"><a href="{PLANNING_LINK}">
        Plan General de Ordenación Urbana (PGOU) y sus modificaciones</a></section>'''
        row = ArratzuaUbarrundiaAyuntamientoAdapter.parse_planning_inventory(page)[0]
        self.assertEqual(row["codigo_ine"], "01008")
        self.assertEqual(row["url"], PLANNING_LINK)
        self.assertEqual(row["inventory_url"], PLANNING_PAGE)
        self.assertFalse(row["publication_ready"])


if __name__ == "__main__":
    unittest.main()
