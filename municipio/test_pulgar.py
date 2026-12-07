import unittest

from municipio.adapters.pulgar import parse_archive, read_archive


class PulgarArchiveTests(unittest.TestCase):
    def test_non_urban_notice_is_preserved(self):
        page = '''<article class="post category-noticias"><div class="date_label">29 abril, 2025</div><h2 class="entry-title"><a href="/acta-definitiva-tribunal/">Acta definitiva tribunal auxiliar administrativo</a></h2><div class="entry-content">Resultado definitivo del proceso selectivo municipal.</div><a href="/uploads/acta.pdf">PDF</a></article>'''
        rows, next_page = parse_archive(page, "https://www.ayuntamientopulgar.es/blog/")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Acta definitiva tribunal auxiliar administrativo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-04-29")
        self.assertEqual(rows[0]["categoria"], "noticias")
        self.assertEqual(rows[0]["adjuntos"], ["https://www.ayuntamientopulgar.es/uploads/acta.pdf"])

    def test_reads_all_pages_and_deduplicates(self):
        pages = {
            "https://www.ayuntamientopulgar.es/blog/": '''<article><h2><a href="/edicto/">EDICTO</a></h2><time datetime="2025-04-29">29/04/2025</time></article><a class="next page-numbers" href="/blog/page/2/">Siguiente</a>''',
            "https://www.ayuntamientopulgar.es/blog/page/2/": '''<article><h2><a href="/edicto/">EDICTO</a></h2></article><article><h2><a href="/consulta-ordenanza/">Consulta de ordenanza ganadera</a></h2></article>''',
        }
        visited = []
        def fetch(url):
            visited.append(url)
            return pages[url]
        result = read_archive("https://www.ayuntamientopulgar.es/blog/", fetch=fetch)
        self.assertEqual(visited, list(pages))
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"EDICTO", "Consulta de ordenanza ganadera"})


if __name__ == "__main__":
    unittest.main()
