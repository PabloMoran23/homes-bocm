from __future__ import annotations

import unittest
from municipio.adapters.santovenia_de_la_valdoncina import (
    ARCHIVE,
    parse_archive_detail,
    parse_archive_page,
    parse_employment_index,
    read_archive,
)


def listing(title: str, slug: str, published: str) -> str:
    return (
        '<div class="par"><h3><a href="/_contenidos/tablon-de-anuncios/'
        f'{slug}.html">{title}</a></h3><strong>Fecha de publicación: </strong>'
        f'{published}<br/></div><hr />'
    )


class SantoveniaArchiveTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_explicit_publication_date(self):
        page = listing(
            "Bando contratación de tres socorristas para temporada 2015",
            "bando_contratacion_socorristas",
            "Fri May 15 00:00:00 CEST 2015",
        )
        rows, pages = parse_archive_page(page, ARCHIVE)
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando contratación de tres socorristas para temporada 2015")
        self.assertEqual(rows[0]["fecha_publicacion"], "2015-05-15")
        self.assertTrue(rows[0]["id"].startswith("santovenia-archive-"))

    def test_reads_all_linked_archive_pages(self):
        page1 = listing("Aviso de autobús", "aviso_bus", "Thu Jul 02 00:00:00 CEST 2015")
        page1 += '<a href="?page=2">2</a><a href="?page=2">Siguiente »</a>'
        page2 = listing("Bando de empleo", "bando_empleo", "Fri May 15 00:00:00 CEST 2015")
        calls: list[str] = []

        def fetch(url: str) -> str:
            calls.append(url)
            return {ARCHIVE: page1, f"{ARCHIVE}?page=2": page2}[url]

        result = read_archive(fetch=fetch, delay_s=0)
        self.assertEqual(calls, [ARCHIVE, f"{ARCHIVE}?page=2"])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_archive_page_failure_marks_partial_coverage(self):
        page1 = listing("Aviso", "aviso", "Thu Jul 02 00:00:00 CEST 2015")
        page1 += '<a href="?page=2">2</a>'

        def fetch(url: str) -> str:
            if url == ARCHIVE:
                return page1
            raise OSError("temporary failure")

        result = read_archive(fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)

    def test_detail_keeps_attachment_links(self):
        row = {
            "id": "x", "url": "https://www.aytosantoveniadelavaldoncina.es/_contenidos/tablon-de-anuncios/a.html",
            "titulo": "Bando",
        }
        detail = '<div id="contenido-7"><h2>Bando</h2><p>Texto publicado para la ciudadanía.</p><a href="docs/bando.pdf">Descargar Bando</a></div>'
        parsed = parse_archive_detail(detail, row)
        self.assertIn("Texto publicado", parsed["descripcion"])
        self.assertEqual(parsed["documentos"][0]["url"], "https://www.aytosantoveniadelavaldoncina.es/_contenidos/tablon-de-anuncios/docs/bando.pdf")

    def test_dedicated_employment_list_is_included_without_inventing_a_date(self):
        page = (
            '<div id="contenido-1"><h2>Ofertas de Empleo</h2><ul><li>'
            '<a href="/ayuntamiento/empleo/puesto.html">Oferta municipal</a>'
            '</li></ul></div>'
        )
        rows = parse_employment_index(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Oferta municipal")
        self.assertIsNone(rows[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
