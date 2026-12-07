import unittest

from municipio.adapters.villabona import parse_notice_page


class VillabonaParserTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_with_attachment(self):
        page = '''<div class="journal-content-article"><h1>Anuncios</h1>
        <div class="destacado_relacionados"><h3>Exposición de listas de jurados</h3>
        <p class="descripcion">Aviso del proceso electoral.</p><ul>
        <li><a href="/documents/jurado.pdf">Relación provisional</a></li></ul></div></div>'''
        rows, next_page = parse_notice_page(page, "https://www.villabona.eus/es/anuncios")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Exposición de listas de jurados")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.villabona.eus/documents/jurado.pdf")

    def test_follows_pagination_link(self):
        first = '''<div class="journal-content-article"><h1>Anuncios</h1>
        <div class="destacado_relacionados"><h3>Primera</h3></div></div>
        <a rel="next" href="?page=2">Siguiente</a>'''
        rows, next_page = parse_notice_page(first, "https://www.villabona.eus/es/anuncios")
        self.assertEqual([row["titulo"] for row in rows], ["Primera"])
        self.assertEqual(next_page, "https://www.villabona.eus/es/anuncios?page=2")

    def test_id_stable_and_uses_document_identity(self):
        card = '''<div class="journal-content-article"><h1>Anuncios</h1>
        <div class="destacado_relacionados"><h3>Aviso</h3><ul>
        <li><a href="/documents/shared.pdf?download=1">Documento</a></li></ul></div></div>'''
        first, _ = parse_notice_page(card, "https://www.villabona.eus/es/anuncios")
        second, _ = parse_notice_page(card, "https://www.villabona.eus/eu/iragarkiak")
        self.assertEqual(first[0]["id"], second[0]["id"])


if __name__ == "__main__":
    unittest.main()
