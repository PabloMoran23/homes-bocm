import unittest

from municipio.adapters.fortuna import merge_notice_pages, parse_board_page


def page(record_id, publication_ref, title, description, published, withdrawn, organ, department, expediente):
    values = [record_id, publication_ref, "", "", title, description, published, withdrawn,
              organ, department, "", expediente, ""]
    js_values = ",\n".join("'" + value.replace("\\", "\\\\").replace("'", "\\'") + "'" for value in values)
    return "<script>listaJS[j] = [" + js_values + "]; dHtml += \"<a onclick=\\\"verDoc(77);\\\"><i></i>Documento</a>\";</script>"


class FortunaBoardParserTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_keeps_source_metadata_and_attachment(self):
        source = page(
            "250", "2987/2026",
            "Listado provisional de admitidos y excluidos en el proceso selectivo de cinco plazas de agente de Policía Local",
            "<p>Proceso selectivo de cinco plazas. Expediente 866/2026.</p>",
            "01/12/2026 15:07", "21/01/2027 15:07", "Alcaldía", "", "866/2026",
        )
        rows = parse_board_page(source)
        self.assertEqual(len(rows), 1)
        notice = rows[0]
        self.assertIn("proceso selectivo", notice["titulo"].lower())
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notice["fecha_retirada"], "2027-01-21")
        self.assertEqual(notice["expediente"], "866/2026")
        self.assertEqual(notice["organo"], "Alcaldía")
        self.assertEqual(notice["documentos"][0]["url"].split("idDoc=")[-1], "77")

    def test_merges_and_deduplicates_multiple_source_pages(self):
        first = page("1", "PUB-1", "Bando de información general", "Aviso municipal.",
                     "02/06/2026 10:00", "", "Alcaldía", "", "EXP-1")
        second = page("2", "PUB-2", "Aprobación de ordenanza", "Texto de la ordenanza.",
                      "03/06/2026 11:00", "", "Pleno", "", "EXP-2")
        rows = merge_notice_pages([first, second, first])
        self.assertEqual([row["referencia"] for row in rows], ["PUB-1", "PUB-2"])

    def test_missing_source_date_stays_empty(self):
        source = page("3", "PUB-3", "Aviso de servicio", "Descripción.", "", "", "", "", "")
        notice = parse_board_page(source)[0]
        self.assertIsNone(notice["fecha_publicacion"])
        self.assertIsNone(notice["fecha_retirada"])


if __name__ == "__main__":
    unittest.main()
