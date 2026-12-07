import unittest
from urllib.parse import parse_qs, urlsplit

from municipio.adapters.arbo import parse_archive_page, read_archive


def archive_page(cards, offsets):
    entries = "".join(
        '<article><h3><a href="index.php?id_seccion=80&amp;solo_caja={}">{}</a></h3>'
        '<div class="texto">{} description</div><div class="adjuntos"><a href="file{}.pdf">PDF {}</a></div></article>'.format(
            key, title, title, key, key
        )
        for key, title in cards
    )
    pages = "".join(f'<a href="index.php?id_seccion=80&amp;offset={offset}&amp;cpp=5">{offset}</a>' for offset in offsets)
    return f'<div id="contenido">{entries}<nav>{pages}</nav></div>'


class ArboArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_and_original_attachment_are_kept(self):
        html = archive_page([("991", "Selección de persoal")], [])
        rows, _ = parse_archive_page(html, "https://concellodearbo.es/eportal/portal/index.php?id_seccion=80")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Selección de persoal")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://concellodearbo.es/eportal/portal/file991.pdf")

    def test_reads_all_advertised_pages_and_reports_page_count(self):
        pages = {
            0: archive_page([("1", "Selección de persoal")], [5]),
            5: archive_page([("2", "Aprobación de ordenanza")], [0]),
        }
        visited = []

        def fetch(url):
            offset = int(parse_qs(urlsplit(url).query)["offset"][0])
            visited.append(offset)
            return pages[offset]

        result = read_archive(fetch=fetch)
        self.assertEqual(set(visited), {0, 5})
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2"})


if __name__ == "__main__":
    unittest.main()
