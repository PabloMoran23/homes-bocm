import unittest

from municipio.adapters.rios import BANDOS, EDICTOS, RiosAyuntamientoAdapter, parse_archive, parse_board


class RiosAdapterTests(unittest.TestCase):
    def test_non_urban_notice_keeps_source_fields_and_date(self):
        html = '''<table class="AdvertisementBoardListPanel"><tr>
        <td class="class_name"><a href="/preview-document/123">Aprobación ordenanza fiscal</a></td>
        <td class="class_folderCode">EXP-7</td><td class="class_folderName">Secretaría</td>
        <td class="class_boardCategory">Anuncios</td><td class="class_description">Texto</td>
        <td class="class_dateFrom">05/04/2025</td></tr></table>'''
        [row] = parse_board(html)
        self.assertEqual(row["titulo"], "Aprobación ordenanza fiscal")
        self.assertEqual(row["fecha_publicacion"], "2025-04-05")
        self.assertEqual(row["categoria"], "Anuncios")
        self.assertEqual(row["expediente"], "EXP-7")

    def test_archive_pagination_is_followed_and_deduplicated(self):
        first = '''<article><h3><a href="https://concelloderios.gal/edicto-a/">Edicto A</a></h3>
        <time datetime="2024-01-02T09:00:00+00:00"></time></article>
        <a class="next" href="/category/bandos-gl/page/2/">→</a>'''
        second = '''<article><h3><a href="https://concelloderios.gal/edicto-b/">Edicto B</a></h3></article>'''
        rows1, next1, _ = parse_archive(first, BANDOS, "bandos")
        rows2, next2, _ = parse_archive(second, next1[0], "bandos")
        self.assertEqual(len(rows1), 1)
        self.assertEqual(rows1[0]["fecha_publicacion"], "2024-01-02")
        self.assertEqual(len(rows2), 1)
        self.assertEqual(next2, [])
        empty, _, confirmed = parse_archive("<p>Nada encontrado</p>", EDICTOS, "edictos")
        self.assertEqual(empty, [])
        self.assertTrue(confirmed)

    def test_reader_visits_all_archive_pages_and_unions_sources(self):
        pages = {
            "https://concelloderios.sedelectronica.gal/board": '<table class="AdvertisementBoardListPanel"><tr><td class="class_name">Notice</td><td class="class_dateFrom">01/01/2025</td></tr></table>',
            BANDOS: '<article><h3><a href="https://concelloderios.gal/post-a/">Post A</a></h3></article><a class="next" href="/category/bandos-gl/page/2/">→</a>',
            "https://concelloderios.gal/category/bandos-gl/page/2/": '<article><h3><a href="https://concelloderios.gal/post-b/">Post B</a></h3></article>',
            EDICTOS: '<p>Nada encontrado</p>',
            "https://concelloderios.gal/post-a/": '<div class="entry-content">A</div>',
            "https://concelloderios.gal/post-b/": '<div class="entry-content">B</div>',
        }
        visited = []
        def fetch(url):
            visited.append(url)
            return pages[url]
        result = RiosAyuntamientoAdapter(config={"fetch": fetch, "request_delay_s": 0}).read_anuncios("https://concelloderios.sedelectronica.gal/board")
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(len(visited), 6)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
