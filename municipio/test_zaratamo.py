import unittest

from municipio.adapters.zaratamo import (
    BANDOS,
    BOARD,
    CATEGORY_PAGES,
    SITEMAP,
    TABLON_INDEX,
    ZaratamoAyuntamientoAdapter,
    archived_notice_urls,
    parse_notice_page,
    sitemap_pages,
)


def _urlset(*urls):
    return """<?xml version="1.0" encoding="utf-8"?>
    <urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">{}</urlset>""".format(
        "".join(f"<url><loc>{url}</loc></url>" for url in urls)
    )


def _notice(url, title, category="Otros"):
    return f"""<html><head><title>Ayuntamiento de Zaratamo - {title}</title></head>
    <body><div id="ContenidoPagina">Contenido de la página
    Remitente: Ayuntamiento de Zaratamo Categoría: {category}
    Tiempo de vigencia: 25/11/2026 - 31/12/2026
    Edicto o anuncio: {title} (pdf, 12 KB)
    <a href="/TablonDocumentos/{title.replace(' ', '-')}.pdf">{title}</a>
    Ficheros disponibles:</div></body></html>"""


class ZaratamoNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_published_metadata(self):
        source = "https://www.zaratamo.eus/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/20261125-anuncio-01.aspx"
        html = _notice(source, "Resultados provisionales proceso selectivo", "Otros")
        row = parse_notice_page(html, source)

        self.assertEqual(row["titulo"], "Resultados provisionales proceso selectivo")
        self.assertEqual(row["categoria"], "Otros")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["fecha_inicio_vigencia"], "2026-11-25")
        self.assertEqual(row["fecha_fin_vigencia"], "2026-12-31")
        self.assertTrue(row["adjuntos"][0]["url"].endswith("Resultados-provisionales-proceso-selectivo.pdf"))
        self.assertIsNone(row["expediente"])

    def test_sitemap_index_visits_multiple_archive_pages_and_deduplicates(self):
        page1 = "https://www.zaratamo.eus/sitemap0.xml"
        page2 = "https://www.zaratamo.eus/sitemap_mobile0.xml"
        notice1 = "https://www.zaratamo.eus/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/20261125-anuncio-01.aspx"
        notice2 = "https://www.zaratamo.eus/es-ES/Tramites/tablonanuncios/ayuntamiento/Paginas/20250508-anuncio-01.aspx"
        index = f"""<sitemapindex xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">
        <sitemap><loc>{page1}</loc></sitemap><sitemap><loc>{page2}</loc></sitemap></sitemapindex>"""
        self.assertEqual(sitemap_pages(index), [page1, page2])
        self.assertEqual(archived_notice_urls(_urlset(notice1)), [notice1])
        self.assertEqual(archived_notice_urls(_urlset(notice1, notice2, notice1)), [notice1, notice2])

        pages = {
            SITEMAP: index,
            page1: _urlset(notice1),
            page2: _urlset(notice2, notice1),
            TABLON_INDEX: "<html><body>Tablón de anuncios</body></html>",
            BOARD: "<html><body>Ayuntamiento Últimos Anuncios</body></html>",
            BANDOS: "<html><body><h1>Bandos</h1></body></html>",
            notice1: _notice(notice1, "Resultados provisionales proceso selectivo"),
            notice2: _notice(notice2, "Adjudicación de plaza", "Otros"),
        }
        pages.update({url: "<html><body>Ayuntamiento Listado público</body></html>" for url in CATEGORY_PAGES})
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = ZaratamoAyuntamientoAdapter("zaratamo").read_anuncios(BOARD, fetch=fetch)
        self.assertIn(page1, visited)
        self.assertIn(page2, visited)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
