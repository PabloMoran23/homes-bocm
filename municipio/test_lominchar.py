import unittest

from municipio.adapters.lominchar import _archive_page, _detail


class LomincharArchiveTests(unittest.TestCase):
    def test_paginates_and_keeps_non_urbanism_notice(self):
        first = '''<div class="com-content-category-blog">
          <div class="com-content-category-blog__item"><h2><a href="/ayuntamiento/administracion-y-gestion/tablon-de-anuncios/aviso-corte">Aviso: corte de agua</a></h2><div class="article-info">Publicado: 5 Septiembre 2023</div><p>El suministro se interrumpirá temporalmente.</p></div>
          <div class="pagination"><a href="/ayuntamiento/administracion-y-gestion/tablon-de-anuncios?start=4">2</a></div>
        </div>'''
        page1, next_page, verified = _archive_page(
            first, "https://www.ayuntamiento-de-lominchar.es/ayuntamiento/administracion-y-gestion/tablon-de-anuncios"
        )
        self.assertTrue(verified)
        self.assertEqual(len(page1), 1)
        self.assertIn("Aviso", page1[0]["titulo"])
        self.assertEqual(page1[0]["fecha_publicacion"], "2023-09-05")
        self.assertEqual(next_page, "https://www.ayuntamiento-de-lominchar.es/ayuntamiento/administracion-y-gestion/tablon-de-anuncios?start=4")

        second = '''<div class="com-content-category-blog">
          <div class="com-content-category-blog__item"><h2><a href="/ayuntamiento/administracion-y-gestion/tablon-de-anuncios/empleo">Convocatoria de empleo municipal</a></h2><div class="article-info">Publicado: 6 Septiembre 2023</div></div>
        </div>'''
        page2, next_page, verified = _archive_page(second, "https://www.ayuntamiento-de-lominchar.es/ayuntamiento/administracion-y-gestion/tablon-de-anuncios?start=4")
        self.assertTrue(verified)
        self.assertEqual(len(page2), 1)
        self.assertIsNone(next_page)
        self.assertEqual(page2[0]["fecha_publicacion"], "2023-09-06")

    def test_detail_extracts_published_date_description_and_document(self):
        html = '''<article class="com-content-article"><div class="article-info">Publicado: 28 Noviembre 2023</div>
          <div class="com-content-article__body"><p>Se publica el aviso municipal.</p>
          <a href="/images/publicaciones/tablon/2023/aviso.pdf">Descargar documento</a></div></article>'''
        row = _detail(html, "https://www.ayuntamiento-de-lominchar.es/aviso")
        self.assertEqual(row["fecha_publicacion"], "2023-11-28")
        self.assertIsNone(row["categoria"])
        self.assertIn("aviso municipal", row["descripcion"])
        self.assertEqual(row["adjuntos"], ["https://www.ayuntamiento-de-lominchar.es/images/publicaciones/tablon/2023/aviso.pdf"])

    def test_preserves_published_original_category(self):
        html = '''<article class="com-content-article"><div class="article-info">Detalles Categoría: Avisos Publicado: 09 Enero 2024</div>
          <div class="com-content-article__body">Se va a cortar el agua.</div></article>'''
        row = _detail(html, "https://www.ayuntamiento-de-lominchar.es/ayuntamiento/avisos/corte-agua")
        self.assertEqual(row["categoria"], "Avisos")
        self.assertEqual(row["fecha_publicacion"], "2024-01-09")


if __name__ == "__main__":
    unittest.main()
