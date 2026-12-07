import unittest

from municipio.adapters.algamitas import parse_board_page, read_board_pages


def row(reference, category, title, date, detail_url=None):
    detail_url = detail_url or f"/tablon-1.0/servlet/obtenerAnuncio?idAnuncio={reference}"
    cells = ["41008", str(reference), category, detail_url, "", title, "ALCALDÍA", date,
             "C", f"permanent-{reference}", "", ""]
    return "<tr>" + "".join(f"<td>{cell}</td>" for cell in cells) + "</tr>"


class AlgamitasBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_original_category_and_explicit_date(self):
        page = "<table class='displaytag'>" + row(
            263, "Bandos", "Aviso municipal de prueba", "04/09/2026 14:29:29"
        ) + "</table>"
        records, next_page = parse_board_page(page, "https://sede.algamitas.es/tablon-1.0/do/entradaPublica?ine=41008")
        self.assertIsNone(next_page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Bandos")
        self.assertEqual(records[0]["titulo"], "Aviso municipal de prueba")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-09-04")
        self.assertEqual(records[0]["expediente"], "263")
        self.assertTrue(records[0]["url"].startswith("https://sede.algamitas.es/"))

    def test_reads_and_deduplicates_all_pages(self):
        first = "<table class='displaytag'>" + row(
            263, "Bandos", "Aviso", "04/09/2026 14:29:29"
        ) + "</table><a rel='next' href='?page=2'>Siguiente</a>"
        second = "<table class='displaytag'>" + row(
            262, "Empleo", "Proceso selectivo", "26/08/2026 11:14:13"
        ) + row(263, "Bandos", "Aviso", "04/09/2026 14:29:29") + "</table>"
        base = "https://sede.algamitas.es/tablon-1.0/do/entradaPublica?ine=41008"
        pages = {
            base: first,
            "https://sede.algamitas.es/tablon-1.0/do/entradaPublica?page=2": second,
        }
        result = read_board_pages(base, pages.__getitem__)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({r["expediente"] for r in result.anuncios}, {"262", "263"})

    def test_marks_page_loop_as_truncated(self):
        page = "<table class='displaytag'>" + row(
            263, "Bandos", "Aviso", "04/09/2026"
        ) + "</table><a rel='next' href='?page=1'>Siguiente</a>"
        base = "https://sede.algamitas.es/tablon-1.0/do/entradaPublica?ine=41008"
        result = read_board_pages(base, lambda _: page)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
