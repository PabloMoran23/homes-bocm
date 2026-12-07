import unittest

from municipio.adapters.a_bana import ABanaAyuntamientoAdapter, BOARD, parse_listing


def listing(page, entries, pages):
    notices = "".join(
        f'<div class="noticia top40"><h3><a href="/sxc/gl/informacion/tablon/2026/{key}.html">{category}</a></h3>'
        f'<p class="fecha">{day}/06/2026</p><p>{title}</p></div>'
        for key, category, day, title in entries
    )
    links = "".join(f'<a href="/sxc/gl/informacion/tablon/index.html?page={n}">{n}</a>' for n in pages)
    return f'<div>{notices}<div id="pagination">{links}</div></div>'


def detail(category, date_text, title):
    return f'''<h2>{category}</h2><div>{date_text}</div>
    <p class="top40">{title}</p><div class="article"><p>EXP: 2026/G003/000001</p>
    <p>{title} - public notice details.</p><a href="/sxc/export/sites/abana/notice.pdf">Notice PDF</a></div>'''


class ABanaAdapterTests(unittest.TestCase):
    def test_listing_parses_all_categories_dates_and_pagination(self):
        html = listing(1, [("notice-1", "EMPrego", "04", "Open recruitment notice")], [1, 2])
        rows, pages = parse_listing(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "EMPrego")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-06-04")
        self.assertEqual(rows[0]["url"], "https://sede.concellodabana.gal/sxc/gl/informacion/tablon/2026/notice-1.html")
        self.assertEqual(len(pages), 2)

    def test_live_reader_walks_multiple_pages_and_keeps_non_urbanism_notice(self):
        page1 = BOARD
        page2 = BOARD + "?page=2"
        first = listing(1, [("notice-1", "EMPREGO", "04", "Open recruitment notice")], [1, 2])
        second = listing(2, [("notice-2", "CULTURA", "03", "Summer music event")], [1, 2])
        responses = {
            page1: first,
            page2: second,
            "https://sede.concellodabana.gal/sxc/gl/informacion/tablon/2026/notice-1.html": detail("EMPREGO", "04/06/2026", "Open recruitment notice"),
            "https://sede.concellodabana.gal/sxc/gl/informacion/tablon/2026/notice-2.html": detail("CULTURA", "03/06/2026", "Summer music event"),
        }
        adapter = ABanaAyuntamientoAdapter("a-bana", {"fetch": responses.__getitem__, "request_delay_s": 0, "sleep": lambda _: None})
        result = adapter.read_anuncios(BOARD)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"EMPREGO", "CULTURA"})
        culture = next(row for row in result.anuncios if row["categoria"] == "CULTURA")
        self.assertEqual(culture["titulo"], "Summer music event")
        self.assertEqual(culture["fecha_publicacion"], "2026-06-03")
        self.assertEqual(culture["expediente"], "2026/G003/000001")
        self.assertEqual(culture["adjuntos"][0]["url"], "https://sede.concellodabana.gal/sxc/export/sites/abana/notice.pdf")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
