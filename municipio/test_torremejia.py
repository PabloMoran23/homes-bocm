import unittest

from municipio.adapters.torremejia import crawl_tablon, parse_detail, parse_tablon_page


def archive_page(cards, next_href=None):
    links = "".join(
        f'<li><a class="abrirModal" href="ver.php?pag={doc}" title="{title}. {day}">'
        f'<span class="opacity-25">{day}</span><span style="font-weight:normal">{title}</span></a></li>'
        for doc, title, day in cards
    )
    next_link = f'<a href="{next_href}">2</a>' if next_href else ''
    return f'<html><ul class="link-list">{links}</ul>{next_link}</html>'


class TorremejiaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = archive_page([("479", "Relación provisional de personas preseleccionadas", "04-12-2026")])
        records, next_url = parse_tablon_page(page, "https://torremejia.es/tablon.php")
        self.assertEqual(next_url, [])
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Relación provisional de personas preseleccionadas")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(records[0]["id"], "torremejia-dip-tablon-479")

    def test_extracts_source_attachment_and_description(self):
        detail = '''<div class="containerpopup"><h3>ANUNCIO</h3><div class="descr"></div>
        <div><span><strong>Fecha de Alta:</strong> 28/11/2024</span>
        <a href="./documentos/plan.pdf">MODIFICACIÓN PUNTUAL</a>
        <span><strong>Descripción:</strong> MODIFICACIÓN PUNTUAL PGM</span></div></div>'''
        parsed = parse_detail(detail, "https://torremejia.es/ver.php?pag=375")
        self.assertEqual(parsed["descripcion"], "MODIFICACIÓN PUNTUAL PGM")
        self.assertEqual(parsed["adjuntos"][0]["url"], "https://torremejia.es/documentos/plan.pdf")
        self.assertEqual(parsed["adjuntos"][0]["fecha_alta"], "2024-11-28")

    def test_crawls_and_deduplicates_all_exposed_pages(self):
        pages = {
            "https://torremejia.es/tablon.php": archive_page(
                [("479", "Bases de empleo municipal", "04-12-2026")], "/tablon.php?ini=10"
            ),
            "https://torremejia.es/tablon.php?ini=10": archive_page(
                [("478", "Aviso de horarios", "17-11-2026"), ("479", "Bases de empleo municipal", "04-12-2026")]
            ),
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = crawl_tablon(fetch=fetch)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(set(visited), set(pages))
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"478", "479"})


if __name__ == "__main__":
    unittest.main()
