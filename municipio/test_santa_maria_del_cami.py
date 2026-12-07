import unittest

from municipio.adapters.santa_maria_del_cami import ARCHIVE_URL, parse_archive_page, read_archive


def archive_page(entries, next_href=None):
    links = "".join(
        f'<div class="views-row"><span class="views-field-title"><a href="{href}">{title}</a></span></div>'
        for href, title in entries
    )
    next_html = f'<li class="pager__item--next"><a href="{next_href}">Next</a></li>' if next_href else ""
    return f'<div class="view-advertisements"><div class="view-content">{links}</div><ul class="pager">{next_html}</ul></div>'


class SantaMariaDelCamiAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_and_attachment_are_retained(self):
        detail_url = ARCHIVE_URL + "/oferta-biblioteca"
        listing = archive_page([("/ca/anuncis/oferta-biblioteca", "Oferta SOIB Auxiliar de Biblioteca")])
        detail = '<main><h1>Oferta SOIB Auxiliar de Biblioteca</h1><div class="field__item"><a href="/sites/cilma_santa_maria/files/bases.pdf">Bases</a></div></main>'
        record = parse_archive_page(listing, ARCHIVE_URL, fetch=lambda url: detail)[0][0]
        self.assertIn("Biblioteca", record["titulo"])
        self.assertEqual(record["url"], detail_url)
        self.assertEqual(record["adjuntos"], [{"titulo": "Bases", "url": "https://ajsantamariadelcami.net/sites/cilma_santa_maria/files/bases.pdf"}])
        self.assertIsNone(record["fecha_publicacion"])

    def test_archive_pagination_visits_every_page_and_deduplicates(self):
        first = archive_page([("/ca/anuncis/a", "A")], "?page=1")
        second = archive_page([("/ca/anuncis/b", "B")])
        details = {
            "https://ajsantamariadelcami.net/ca/anuncis/a": "<main>A detail</main>",
            "https://ajsantamariadelcami.net/ca/anuncis/b": "<main>B detail</main>",
        }
        visited = []

        def fetch(url):
            visited.append(url)
            if url == ARCHIVE_URL:
                return first
            if url == ARCHIVE_URL + "?page=1":
                return second
            return details[url]

        result = read_archive(fetch=fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn(ARCHIVE_URL + "?page=1", visited)

    def test_archive_parser_rejects_unexpected_page(self):
        with self.assertRaises(ValueError):
            parse_archive_page("<html><body>not an archive</body></html>")


if __name__ == "__main__":
    unittest.main()
