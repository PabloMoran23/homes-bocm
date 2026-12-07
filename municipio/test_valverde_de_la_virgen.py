import unittest

from municipio.adapters.valverde_de_la_virgen import (
    ARCHIVE_URL,
    parse_archive_page,
    read_municipal_archive,
)


def archive_page(title, slug, date, next_href=None):
    pagination = f'<a href="{next_href}">Siguiente »</a>' if next_href else ""
    return f'''<html><body><div class="par"><h3><a href="/_contenidos/tablon-de-anuncios/2026/{slug}.html">{title}</a></h3>
    Fecha de publicación: {date} Boletín: 12</div>{pagination}</body></html>'''


class ValverdeArchiveTests(unittest.TestCase):
    def test_reads_all_pages_and_includes_non_urbanism_notice(self):
        pages = {
            ARCHIVE_URL: archive_page("Bases para selección de personal", "empleo", "Mon Dec 07 00:00:00 CET 2026", "?page=2"),
            "https://www.aytovalverdedelavirgen.es/ayuntamiento/tablon-de-anuncios/index1.html?page=2": archive_page(
                "Aprobación de ordenanza municipal", "ordenanza", "December 6, 2026"
            ),
        }
        details = {
            f"https://www.aytovalverdedelavirgen.es/_contenidos/tablon-de-anuncios/2026/{slug}.html":
                f"<html><body><main><p>Texto oficial de {slug}</p><a href='/export/sites/documento.pdf'>Descargar PDF</a></main></body></html>"
            for slug in ("empleo", "ordenanza")
        }
        requested = []

        def fake_fetch(url):
            requested.append(url)
            if url in pages:
                return pages[url]
            if url in details:
                return details[url]
            raise AssertionError(f"Unexpected URL: {url}")

        result = read_municipal_archive(fetch=fake_fetch)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        by_title = {row["titulo"]: row for row in result.anuncios}
        employment = by_title["Bases para selección de personal"]
        self.assertEqual(employment["fecha_publicacion"], "2026-12-07")
        self.assertEqual(employment["fuente"], "web_municipal")
        self.assertEqual(employment["adjuntos"][0]["url"], "https://www.aytovalverdedelavirgen.es/export/sites/documento.pdf")
        self.assertIn("Texto oficial", employment["descripcion"])
        self.assertTrue(any(url.endswith("?page=2") for url in requested))

    def test_pagination_loop_is_reported_as_truncated(self):
        one = archive_page("Aviso general", "aviso", "December 6, 2026", "?page=2")
        two_url = "https://www.aytovalverdedelavirgen.es/ayuntamiento/tablon-de-anuncios/index1.html?page=2"
        two = archive_page("Aviso general", "aviso", "December 6, 2026", "?page=2")
        detail = "https://www.aytovalverdedelavirgen.es/_contenidos/tablon-de-anuncios/2026/aviso.html"
        result = read_municipal_archive(
            fetch=lambda url: {ARCHIVE_URL: one, two_url: two, detail: "<html><body>Detalle</body></html>"}[url],
            max_pages=5,
        )
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
