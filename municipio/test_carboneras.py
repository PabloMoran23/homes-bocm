import unittest

from municipio.adapters.carboneras import parse_dipalme_page, read_dipalme_pages


def page(title, unid, next_href=None):
    nav = ""
    if next_href:
        nav = f'<td class="domino-view-nav-next"><a href="{next_href}">Next</a></td>'
    return f"""<html><body>
      <tr class="domino-viewentry"><td></td><td><b>Información pública</b></td></tr>
      <tr class="domino-viewentry"><td></td><td><a href="/{unid}?OpenDocument">{title}</a></td></tr>
      <table><tr>{nav}</tr></table>
    </body></html>"""


class CarbonerasNoticeReaderTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_category(self):
        rows, _ = parse_dipalme_page(
            page("Aprobación del presupuesto municipal", "a" * 32),
            "https://www.dipalme.org/Servicios/Tablon/Tablon.nsf/view?OpenView",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aprobación del presupuesto municipal")
        self.assertEqual(rows[0]["categoria"], "Información pública")
        self.assertTrue(rows[0]["id"].startswith("dipalme-carboneras-"))

    def test_reader_follows_all_pages_and_deduplicates(self):
        first = page("Bando municipal", "1" * 32, "?Start=2")
        second = page("Aprobación del presupuesto", "2" * 32)
        seen = []

        def fake_fetch(url):
            seen.append(url)
            if "OpenDocument" in url:
                return "<html><body>Ficha pública</body></html>"
            if "Start=2" in url:
                return second
            return first

        rows, pages, truncated = read_dipalme_pages(
            fake_fetch, "https://www.dipalme.org/view?OpenView", max_pages=4
        )
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertTrue(any("Start=2" in url for url in seen))


if __name__ == "__main__":
    unittest.main()
