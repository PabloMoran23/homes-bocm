import unittest

from municipio.adapters.irura import BOARD_EU_URL, EMPLOYMENT_URL, IruraAyuntamientoAdapter, parse_board_page


class IruraParserTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_category(self):
        page = """<main id="content"><h1>Convocatoria de empleo público</h1>
        <ul><li><a href="/documents/1/convocatoria.pdf">Empleo</a></li></ul></main>"""
        rows, _ = parse_board_page(page, "https://www.irura.eus/es/iragarki-taula")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.irura.eus/documents/1/convocatoria.pdf")

    def test_reads_all_pages_and_deduplicates(self):
        first = """<main id="content"><h1>Convocatoria</h1><ul><li><a href="/documents/1/a.pdf">Empleo</a></li></ul>
        <a rel="next" href="?page=2">Siguiente</a></main>"""
        second = """<main id="content"><h1>Subvención</h1><ul><li><a href="/documents/2/b.pdf">Ayudas</a></li></ul></main>"""
        second += """<h1>Convocatoria</h1><ul><li><a href="/documents/1/a.pdf">Empleo</a></li></ul>"""
        pages = {
            "https://www.irura.eus/es/iragarki-taula": first,
            "https://www.irura.eus/es/iragarki-taula?page=2": second,
            BOARD_EU_URL: "<main id='content'><h1>Deialdia</h1><ul><li><a href='/documents/1/a.pdf'>Enplegua</a></li></ul></main>",
            EMPLOYMENT_URL: "<html><body>No hay convocatorias</body></html>",
        }
        adapter = IruraAyuntamientoAdapter("irura")
        result = adapter.read_anuncios("https://www.irura.eus/es/iragarki-taula", fetch=pages.__getitem__)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria", "Subvención"])
        self.assertEqual(result.clicks, 3)
        self.assertFalse(result.truncated)

    def test_dates_are_only_emitted_when_explicit(self):
        page = "<main id='content'><h1>Subvención</h1><ul><li><a href='/documents/2/b.pdf'>Publicado el 2/3/2025</a></li></ul></main>"
        rows, _ = parse_board_page(page, "https://www.irura.eus/es/iragarki-taula")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-03-02")


if __name__ == "__main__":
    unittest.main()
