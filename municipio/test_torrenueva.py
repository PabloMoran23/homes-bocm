import unittest
from unittest.mock import patch

from municipio.adapters.torrenueva import ARCHIVE_URL, parse_archive_page, read_archive


class TorrenuevaArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_and_metadata(self):
        page = '''<html><body><div class="item">
          <h2><a href="/ayuntamiento/administracion-y-gestion/publicaciones-municipales/anuncio-licitacion-barra">Anuncio Licitación de Barra Salón Silos</a></h2>
          <time>16 Noviembre 2026</time><p>Procedimiento para adjudicar la barra de Nochevieja.</p>
          <a href="/images/publicaciones/tablon_anuncios/2026/bases.pdf">Bases</a>
        </div></body></html>'''
        rows, next_page = parse_archive_page(page, ARCHIVE_URL)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["titulo"], "Anuncio Licitación de Barra Salón Silos")
        self.assertEqual(row["fecha_publicacion"], "2026-11-16")
        self.assertEqual(row["categoria"], "Publicaciones Municipales")
        self.assertEqual(row["adjuntos"][0]["url"], "https://www.ayuntamientotorrenueva.es/images/publicaciones/tablon_anuncios/2026/bases.pdf")
        self.assertTrue(row["id"].startswith("torrenueva-web-"))

    def test_reads_all_linked_archive_pages(self):
        second = ARCHIVE_URL + "?start=2"
        first_article = "https://www.ayuntamientotorrenueva.es/ayuntamiento/administracion-y-gestion/publicaciones-municipales/anuncio-1"
        second_article = "https://www.ayuntamientotorrenueva.es/ayuntamiento/administracion-y-gestion/publicaciones-municipales/anuncio-2"
        pages = {
            ARCHIVE_URL: f'''<div class="item"><h2><a href="{first_article}">Bando de corte de agua</a></h2><time>3 Mayo 2026</time></div><a href="?start=2">Siguiente</a>''',
            second: f'''<div class="item"><h2><a href="{second_article}">Bases de torneo deportivo</a></h2><time>4 Mayo 2026</time></div>''',
            first_article: '''<article class="item-page"><h1 class="article-title">Bando de corte de agua</h1><dd class="published">3 Mayo 2026</dd><dd class="category-name">Publicaciones Municipales</dd><section class="article-content">Corte de agua por mantenimiento. <a href="/docs/bando.pdf">Bando PDF</a></section></article>''',
            second_article: '''<article class="item-page"><h1 class="article-title">Bases de torneo deportivo</h1><dd class="published">4 Mayo 2026</dd><dd class="category-name">Publicaciones Municipales</dd><section class="article-content">Inscripción para torneo local.</section></article>''',
        }
        visited = []
        def fetch(url):
            visited.append(url)
            return pages[url]
        result = read_archive(fetch=fetch, delay_s=0)
        self.assertEqual(visited, [ARCHIVE_URL, first_article, second, second_article])
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 2)
        self.assertEqual({r["fecha_publicacion"] for r in result.anuncios}, {"2026-05-03", "2026-05-04"})
        self.assertEqual(result.anuncios[0]["descripcion"], "Corte de agua por mantenimiento. Bando PDF")
        self.assertEqual(result.anuncios[0]["adjuntos"][0]["url"], "https://www.ayuntamientotorrenueva.es/docs/bando.pdf")

    def test_failed_later_page_keeps_rows_and_marks_truncated(self):
        def fetch(url):
            if "start=" in url:
                raise OSError("temporary failure")
            return '''<div class="item"><h2><a href="/ayuntamiento/administracion-y-gestion/publicaciones-municipales/aviso">Aviso municipal</a></h2></div><a href="?start=2">Siguiente</a>'''
        result = read_archive(fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
