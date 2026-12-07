import unittest
from unittest.mock import patch

from municipio.adapters.sabiote import ARCHIVE_URL, SabioteAyuntamientoAdapter, parse_archive_page, parse_post
from municipio.gestiona_board import BoardResult


class SabioteAdapterTest(unittest.TestCase):
    def test_archive_page_includes_non_urbanism_notice_and_next_page(self):
        page = '''<div class="post-item"><h5 class="post-title"><a href="https://sabiote.com/convocatoria-empleo/">Convocatoria de empleo público</a></h5><time datetime="2026-03-04T10:00:00+01:00"></time></div>
        <div class="pagination"><a class="page-numbers" href="https://sabiote.com/categoria/tablon-de-anuncios/page/2/">2</a></div>'''
        rows, next_page = parse_archive_page(page, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(next_page, "https://sabiote.com/categoria/tablon-de-anuncios/page/2/")

    def test_post_keeps_explicit_date_description_and_attachment(self):
        page = '''<h1 class="entry-title">Convocatoria de empleo público</h1>
        <div class="entry-meta">Publicado el 4 de marzo de 2026</div>
        <div class="entry-content"><p>Proceso selectivo municipal.</p><a href="/wp-content/uploads/2026/03/bases.pdf">Bases</a></div>
        <a rel="category tag" href="/categoria/tablon-de-anuncios/">Tablón de anuncios</a>'''
        row = parse_post(page, "https://sabiote.com/convocatoria-empleo/", {"titulo": "x", "listado_url": ARCHIVE_URL})
        self.assertEqual(row["fecha_publicacion"], "2026-03-04")
        self.assertIn("Proceso selectivo", row["descripcion"])
        self.assertEqual(row["categoria"], "Tablón de anuncios")
        self.assertEqual(row["adjuntos"][0]["url"], "https://sabiote.com/wp-content/uploads/2026/03/bases.pdf")

    def test_reader_visits_all_archive_pages_and_deduplicates(self):
        first = '''<div class="post-item"><h5 class="post-title"><a href="https://sabiote.com/convocatoria-empleo/">Convocatoria empleo</a></h5></div>
        <a class="page-numbers" href="https://sabiote.com/categoria/tablon-de-anuncios/page/2/">2</a>'''
        second = '''<div class="post-item"><h5 class="post-title"><a href="https://sabiote.com/plan-urbano/">Plan urbano</a></h5></div>'''
        details = {
            "https://sabiote.com/convocatoria-empleo/": '<h1 class="entry-title">Convocatoria empleo</h1><div class="entry-content">Bases</div>',
            "https://sabiote.com/plan-urbano/": '<h1 class="entry-title">Plan urbano</h1><div class="entry-content">Documento</div>',
        }
        adapter = SabioteAyuntamientoAdapter("sabiote")

        def fake_fetch(url):
            if url == ARCHIVE_URL:
                return first
            if url == "https://sabiote.com/categoria/tablon-de-anuncios/page/2/":
                return second
            return details[url]

        posts = [
            {"link": "https://sabiote.com/convocatoria-empleo/", "title": {"rendered": "Convocatoria empleo"},
             "date_gmt": "2026-03-04T09:00:00", "content": {"rendered": "Bases"}, "categories": [88]},
            {"link": "https://sabiote.com/plan-urbano/", "title": {"rendered": "Plan urbano"},
             "date_gmt": "2026-03-05T09:00:00", "content": {"rendered": "Documento"}, "categories": [88]},
        ]

        def fake_json(url):
            if "categories?slug=" in url:
                return ([{"id": 88, "slug": "tablon-de-anuncios", "name": "Tablón de anuncios", "count": 2}], {})
            return (posts, {"x-wp-totalpages": "1"})

        with patch("municipio.adapters.sabiote.read_board", return_value=BoardResult("https://sabiote.sedelectronica.es/board/", [], 0, False)), \
             patch.object(adapter, "_fetch", side_effect=fake_fetch), \
             patch.object(adapter, "_fetch_json", side_effect=fake_json):
            result = adapter.read_anuncios("https://sabiote.sedelectronica.es/board/")
        self.assertEqual(len(result.anuncios), 2)
        self.assertTrue(any("Convocatoria" in row["titulo"] for row in result.anuncios))
        self.assertEqual(adapter.last_capture["archive_page_count"], 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
