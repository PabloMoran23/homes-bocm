import unittest

from municipio.adapters.hermandad_de_campoo_de_suso import (
    BOARD_URL,
    HermandadDeCampooDeSusoAdapter,
    _page_links,
    _reference_date,
)


class HermandadDeCampooDeSusoAdapterTests(unittest.TestCase):
    def setUp(self):
        self.adapter = HermandadDeCampooDeSusoAdapter(
            slug="hermandad-de-campoo-de-suso", base_url="https://campoodesuso.org"
        )

    def test_includes_non_urbanism_notice_and_municipal_gazette_document(self):
        page = """
        <h1>TABLON DE ANUNCIOS MUNICIPAL</h1>
        <h2>Proceso selectivo</h2>
        <a href="/.cm4all/uproc.php/0/TABLON/2026/bases.pdf?cdp=a">Bases de empleo</a>
        <h2>PUBLICACIONES EN EL BOC</h2>
        <a href="/.cm4all/uproc.php/0/BOC/padrones.pdf?cdp=a">Exposición de padrones</a>
        <a href="/.cm4all/uproc.php/0/TABLON/2026/bases.pdf?cdp=a"><img alt="documento"></a>
        <a href="https://example.org/TABLON/irrelevant.pdf">external</a>
        """
        rows, next_page = _page_links(page, BOARD_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 2)
        by_title = {row["titulo"]: row for row in rows}
        self.assertIn("Bases de empleo", by_title)
        self.assertEqual(by_title["Bases de empleo"]["categoria"], "Proceso selectivo")
        self.assertEqual(by_title["Bases de empleo"]["adjuntos"][0]["url"], by_title["Bases de empleo"]["url"])
        self.assertIn("Exposición de padrones", by_title)

    def test_reads_all_pages_and_deduplicates_repeated_documents(self):
        first = """
        <h1>Tablón</h1>
        <a href="/TABLON/2026/notice.pdf">Aviso municipal</a>
        <a rel="next" href="?page=2">Siguiente</a>
        """
        second = """
        <h1>Archivo</h1>
        <a href="/TABLON/2026/notice.pdf">Aviso municipal repetido</a>
        <a href="/TABLON/2025/other.jpg">Bando vecinal</a>
        """
        calls = []

        def fake_fetch(url):
            calls.append(url)
            return first if len(calls) == 1 else second

        result = self.adapter.read_anuncios(BOARD_URL, fetch=fake_fetch)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(len({row["id"] for row in result.anuncios}), 2)

    def test_reports_page_cap_as_truncated(self):
        first = '<a href="?page=2">Siguiente</a>'
        result = self.adapter.read_anuncios(BOARD_URL, fetch=lambda _url: first, max_pages=1)
        self.assertTrue(result.truncated)

    def test_normalizes_explicit_context_date_without_calling_it_publication_date(self):
        self.assertEqual(_reference_date("Actas del proceso 27 de mayo de 2026"), "2026-05-27")
        self.assertEqual(_reference_date("Cancelación de subasta 24 junio 2026"), "2026-06-24")
        self.assertIsNone(_reference_date("Bases para proceso selectivo 2026"))


if __name__ == "__main__":
    unittest.main()
