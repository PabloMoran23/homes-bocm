import unittest

from municipio.adapters.fuencaliente_de_la_palma import (
    FuencalienteDeLaPalmaAdapter, enrich_post, parse_archive_page,
)


class ArchiveParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_category_date_and_attachments(self):
        archive = '''<div class="item post category-anuncios-y-editos"><h2 class="entry-title"><a href="https://fuencalientedelapalma.es/2026/02/06/ayudas-natalidad/">Bases y Convocatoria de Ayudas a la Natalidad</a></h2><time datetime="2026-02-06">6 febrero 2026</time><div class="cat-links"><a>Subvenciones</a></div></div>'''
        rows, following = parse_archive_page(archive, "https://fuencalientedelapalma.es/category/anuncios-y-editos/")
        self.assertIsNone(following)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-06")
        self.assertIn("Subvenciones", rows[0]["categoria"])
        detail = '''<div class="entry-content"><p>Ayuda municipal.</p><a href="/wp-content/uploads/bases.pdf">Bases</a></div>'''
        enriched = enrich_post(rows[0], detail)
        self.assertEqual(enriched["adjuntos"][0]["url"], "https://fuencalientedelapalma.es/wp-content/uploads/bases.pdf")

    def test_archive_pagination_is_followed_and_deduplicated(self):
        first = '''<div class="item category-anuncios-y-editos"><h2><a href="https://fuencalientedelapalma.es/2026/01/01/uno/">Uno</a></h2></div><a class="next" href="/category/anuncios-y-editos/page/2/">Siguientes</a>'''
        second = '''<div class="item category-anuncios-y-editos"><h2><a href="https://fuencalientedelapalma.es/2026/01/02/dos/">Dos</a></h2></div>'''
        rows1, next_url = parse_archive_page(first, "https://fuencalientedelapalma.es/category/anuncios-y-editos/")
        rows2, next2 = parse_archive_page(second, next_url)
        combined = {row["id"]: row for row in rows1 + rows2 + rows2}
        self.assertEqual(next_url, "https://fuencalientedelapalma.es/category/anuncios-y-editos/page/2/")
        self.assertIsNone(next2)
        self.assertEqual(len(combined), 2)

    def test_planning_inventory_requires_the_official_download(self):
        html = '<h1>Plan General</h1><a href="https://fuencalientedelapalma.es/doc-plangeneral/plangeneral.zip">Descarga el Plan General</a>'
        row = FuencalienteDeLaPalmaAdapter.parse_plan_page(html)
        self.assertEqual(row["codigo_ine"], "38014")
        self.assertIsNone(row["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
