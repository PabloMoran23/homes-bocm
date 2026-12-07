import unittest

from municipio.adapters.ricote import merge_result_pages, next_page_urls, parse_result_page


def result_row(document_id, title, reference, publication, removal, department="", organ="Alcaldía", expediente="EXP-1"):
    values = [document_id, reference, "", "", title, "", publication, removal, organ, department, "", expediente, ""]
    # Match the source's JavaScript array, including source index comments.
    fields = "\n".join(f"{value!r}, //{index}" for index, value in enumerate(values))
    return f"listaJS[j] = [{fields}];\n dHtml += '<hr>';"


class RicoteParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_original_metadata(self):
        page = "function cargarLista() {" + result_row(
            "199", "RESOLUCIÓN DE ALCALDÍA DELEGANDO CELEBRACIÓN MATRIMONIO CIVIL",
            "2990/2026", "03/12/2026 17:05", "23/12/2026 17:05",
            organ="Alcaldía", expediente="530/2026",
        ) + "parent.jQuery(\"#listaTablon\").html(dHtml);"
        records = parse_result_page(page)
        self.assertEqual(len(records), 1)
        row = records[0]
        self.assertEqual(row["titulo"], "RESOLUCIÓN DE ALCALDÍA DELEGANDO CELEBRACIÓN MATRIMONIO CIVIL")
        self.assertEqual(row["categoria"], "Anuncio")
        self.assertEqual(row["procedencia"], "Alcaldía")
        self.assertEqual(row["fecha_publicacion"], "2026-12-03")
        self.assertEqual(row["fecha_fin"], "2026-12-23")
        self.assertEqual(row["expediente"], "530/2026")

    def test_unions_multiple_pages_and_deduplicates(self):
        first = "function cargarLista() {" + result_row(
            "200", "Publicación de padrón de agua", "2842/2026", "04/12/2026 08:38", "12/02/2027 08:38",
        ) + "parent.jQuery(\"#listaTablon\").html(dHtml);"
        second = "function cargarLista() {" + result_row(
            "199", "Resolución de alcaldía", "2990/2026", "03/12/2026 17:05", "23/12/2026 17:05",
        ) + result_row(
            "200", "Publicación de padrón de agua", "2842/2026", "04/12/2026 08:38", "12/02/2027 08:38",
        ) + "parent.jQuery(\"#listaTablon\").html(dHtml);"
        records = merge_result_pages([first, second])
        self.assertEqual([row["documento_id"] for row in records], ["200", "199"])

    def test_detects_explicit_next_page_link(self):
        current = "https://sede.ricote.regiondemurcia.es/web/tablonEdictos.do?opcion=5"
        html = '<a class="pagination next" href="/web/tablonEdictos.do?opcion=5&amp;pagina=2">Siguiente</a>'
        self.assertEqual(
            next_page_urls(html, current),
            ["https://sede.ricote.regiondemurcia.es/web/tablonEdictos.do?opcion=5&pagina=2"],
        )


if __name__ == "__main__":
    unittest.main()
