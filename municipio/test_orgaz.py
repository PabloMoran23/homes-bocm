import unittest
from unittest.mock import patch

from municipio.adapters.orgaz import OrgazAyuntamientoAdapter, _iso_date, parse_notice_page


def panel(title, href, body=""):
    return (f'<div class="panel"><div class="panel-heading"><a href="#x">{title}</a></div>'
            f'<div class="panel-body"><a href="{href}">Documento</a>{body}</div></div>')


class OrgazParserTests(unittest.TestCase):
    def test_explicit_spanish_date_is_iso(self):
        self.assertEqual(_iso_date("Publicado el 16 de Abril de 2026"), "2026-04-16")

    def test_public_notice_and_non_urbanism_job_are_kept(self):
        html = '<div class="panel-group">' + panel(
            "Anuncio de información pública", "documentos/contenidos/1.pdf") + '</div>'
        rows, pages = parse_notice_page(html, "https://ayto-orgaz.es/informacion-publica.php", "información pública")
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio de información pública")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://ayto-orgaz.es/documentos/contenidos/1.pdf")

        job, _ = parse_notice_page(
            '<a href="empleo_ver.php?ref=77">Convocatoria de auxiliar administrativo</a>',
            "https://ayto-orgaz.es/empleo.php", "empleo")
        self.assertEqual(len(job), 1)
        self.assertEqual(job[0]["categoria"], "empleo")
        self.assertTrue(job[0]["url"].endswith("empleo_ver.php?ref=77"))

    def test_reader_follows_explicit_pagination_and_deduplicates(self):
        page1 = ('<div class="panel-group">' + panel("Notice one", "documentos/contenidos/1.pdf")
                 + '</div><a href="informacion-publica.php?page=2">Siguiente</a>')
        page2 = '<div class="panel-group">' + panel("Notice two", "documentos/contenidos/2.pdf") + '</div>'

        class Response:
            def __init__(self, text, url):
                self.text, self.url = text, url
            def raise_for_status(self):
                pass

        class FakeSession:
            def __init__(self):
                self.headers = {}
                self.visited = []
            def get(self, url, timeout):
                self.visited.append(url)
                if url == "https://board.example/":
                    return Response("<html><body>" + "Official municipal notice board response with a valid public notice listing page. " * 4 + "</body></html>", url)
                if url.endswith("informacion-publica.php?page=2"):
                    return Response(page2, url)
                return Response(page1, url)

        adapter = OrgazAyuntamientoAdapter("orgaz")
        fake = FakeSession()
        with patch("municipio.adapters.orgaz.LISTS", (("informacion-publica.php", "información pública"),)), \
             patch("municipio.adapters.orgaz.requests.Session", return_value=fake):
            result = adapter.read_anuncios("https://board.example/")
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("https://ayto-orgaz.es/informacion-publica.php?page=2", fake.visited)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
