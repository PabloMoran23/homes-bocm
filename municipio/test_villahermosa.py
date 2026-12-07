import unittest

from municipio.adapters.villahermosa import (
    BANDOMOVIL_URL,
    parse_planning_inventory,
    read_bandomovil_archive,
    read_wordpress_archive,
)


def post(post_id, title, link, published, categories, content=""):
    return {
        "id": post_id,
        "date": published,
        "link": link,
        "title": {"rendered": title},
        "content": {"rendered": content},
        "categories": categories,
    }


class VillahermosaAdapterTests(unittest.TestCase):
    def test_archive_reads_all_pages_and_keeps_non_urbanism_notice(self):
        pages = {
            "https://www.villahermosa.es/wp-json/wp/v2/categories?slug=tablon-informativo&per_page=100": ([{"id": 15, "name": "Tablón informativo"}], {}),
            "https://www.villahermosa.es/wp-json/wp/v2/categories?per_page=100": ([{"id": 15, "name": "Tablón informativo"}, {"id": 22, "name": "Empleo"}], {}),
            "https://www.villahermosa.es/wp-json/wp/v2/posts?categories=15&per_page=100&page=1": ([post(10, "Bolsa de empleo", "https://www.villahermosa.es/bolsa/", "2024-01-02T10:00:00", [15, 22], "Bases de la convocatoria.")], {"X-WP-TotalPages": "2"}),
            "https://www.villahermosa.es/wp-json/wp/v2/posts?categories=15&per_page=100&page=2": ([post(11, "Clases de apoyo", "https://www.villahermosa.es/apoyo/", "2023-12-01T09:00:00", [15], "Inscripciones abiertas.")], {}),
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, pages_read, truncated = read_wordpress_archive(fetch)
        self.assertEqual(pages_read, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["categoria"], ["Tablón informativo", "Empleo"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-01-02")
        self.assertIn("Clases de apoyo", [row["titulo"] for row in rows])
        self.assertEqual(len([url for url in visited if "/posts?" in url]), 2)

    def test_planning_inventory_keeps_original_titles_and_document_links(self):
        markup = '''<div class="wpdm-package"><a href="/download/normas-subsidiarias/">Normas Subsidiarias de Ordenación Municipal</a><span>12 julio 2020</span></div>'''
        rows = parse_planning_inventory(markup)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2020-07-12")
        self.assertTrue(rows[0]["url_documento"].startswith("https://www.villahermosa.es/download/"))

    def test_bandomovil_archive_follows_public_pagination_and_keeps_non_urbanism(self):
        first = '''<a class="evento" title="Bolsa de empleo" href="web_widget.php?municipio=villahermosa&amp;sec=Bando&amp;id=101"><h6>Bolsa de empleo</h6><article><p>Bases de contratación.</p></article><!-- <img src="/userFiles/HR/bases.pdf"> --><span><p>02-Diciembre-2026 10:00</p></span><span><p>Empleo</p></span></a><a href="web_widget.php?municipio=villahermosa&amp;pag=2">2</a>'''
        second = '''<a class="evento" title="Aviso de agua" href="web_widget.php?municipio=villahermosa&amp;sec=Bando&amp;id=102"><h6>Aviso de agua</h6><article><p>Corte programado.</p></article><span><p>01-Diciembre-2026 09:00</p></span><span><p>Avisos</p></span></a>'''
        fetched = []

        def fetch(url):
            fetched.append(url)
            return first if url == BANDOMOVIL_URL else second

        rows, pages_read, truncated = read_bandomovil_archive(fetch)
        self.assertEqual(pages_read, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.bandomovil.com/userFiles/HR/bases.pdf")
        self.assertEqual([row["titulo"] for row in rows], ["Bolsa de empleo", "Aviso de agua"])
        self.assertEqual(len(fetched), 2)


if __name__ == "__main__":
    unittest.main()
