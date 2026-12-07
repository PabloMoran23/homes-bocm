import unittest

from municipio.adapters.ceclavin import (
    MUNICIPAL_ARCHIVE_URL,
    _next_archive_page,
    parse_archive_page,
    parse_detail_page,
)


class CeclavinArchiveTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_explicit_date(self):
        page = '''<div class="card"><span class="card-metadata"><span class="date">viernes, 4 diciembre 2026</span></span>
          <a class="card-title" title="Ir a Convocatoria de empleo público" href="/tablon-de-anuncios/-/asset_publisher/mhQHI2oc3CU1/content/id/32227519">Convocatoria de empleo público</a></div>'''
        rows = parse_archive_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertIn("ceclavin-municipal-archive-32227519", rows[0]["id"])

    def test_follows_exposed_pagination_and_parses_later_page(self):
        first = '''<a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/mhQHI2oc3CU1/content/id/10">Ordenanza</a>
          <div class="taglib-page-iterator"><a rel="next" href="/tablon-de-anuncios/?cur=2">Siguiente</a></div>'''
        second = '''<div class="card"><span class="card-metadata"><span class="date">6 junio 2024</span></span>
          <a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/mhQHI2oc3CU1/content/id/11">Limpieza de vía pública</a></div>'''
        next_page = _next_archive_page(first, MUNICIPAL_ARCHIVE_URL)
        self.assertEqual(next_page, "https://www.ceclavin.es/tablon-de-anuncios/?cur=2")
        rows = parse_archive_page(second, next_page)
        self.assertEqual(rows[0]["titulo"], "Limpieza de vía pública")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-06-06")

    def test_detail_captures_official_document_attachment(self):
        detail = '''<article class="asset-full-content"><p>Resolución municipal.</p>
          <a href="https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-1">BOP-2026-1</a></article>'''
        record = parse_detail_page(detail, "https://www.ceclavin.es/item")
        self.assertIn("Resolución municipal", record["descripcion"])
        self.assertEqual(record["adjuntos"][0]["url"], "https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-1")


if __name__ == "__main__":
    unittest.main()
