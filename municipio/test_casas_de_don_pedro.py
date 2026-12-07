import unittest

from municipio.adapters.casas_de_don_pedro import (
    _walk_listing_pages,
    parse_atom_feed,
    parse_detail,
    parse_expedientes,
)


class FakeResponse:
    def __init__(self, url, text, status_code=200):
        self.url = url
        self.text = text
        self.status_code = status_code


class CasasDeDonPedroAdapterTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_with_published_category(self):
        listing = '''<table><tr id="exp_42"><td>2025</td><td>1</td><td>Expedientes varios</td>
        <td><a href="/portal/tablonVirtual.do?expId=42">Bando formación censo extranjeros</a></td>
        <td>01/10/2025</td><td>15/10/2025</td><td>RESUELTO</td></tr></table>'''
        exp = parse_expedientes(listing, "https://accede.dip-badajoz.es/portal/tablonVirtual.do")
        detail = '''<table><tr id="doc_900"><td><a href="/portal/tablonVirtual.do?documento=900&amp;aDoc=F">Bando formación censo extranjeros</a></td>
        <td>15/10/2025 10:58:34</td><td><a href="/portal/verificarDocumentos.do?codigo=ABC">Evidencias</a></td></tr></table>'''
        result = parse_detail(detail, exp[0], exp[0]["url"])
        self.assertEqual(len(result), 1)
        self.assertEqual(result[0]["categoria"], "Expedientes varios")
        self.assertEqual(result[0]["titulo"], "Bando formación censo extranjeros")
        self.assertEqual(result[0]["fecha_publicacion"], "2025-10-15")
        self.assertTrue(result[0]["url"].startswith("https://"))

    def test_atom_board_entry_has_iso_date_and_stable_source(self):
        feed = '''<feed xmlns="http://www.w3.org/2005/Atom"><entry>
        <id>tag:town,2026:notice-1</id><title>Convocatoria de pleno</title>
        <published>2026-03-04T10:00:00Z</published><category term="Órganos de gobierno"/>
        <link href="https://casasdedonpedro.es/aviso/1"/></entry></feed>'''
        rows = parse_atom_feed(feed, "https://casasdedonpedro.es/atomtablon.php")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["categoria"], "Órganos de gobierno")

    def test_walks_multiple_archive_pages_and_deduplicates(self):
        first_url = "https://accede.dip-badajoz.es/archive?page=1"
        second_url = "https://accede.dip-badajoz.es/archive?page=2"
        first = '''<table><tr id="exp_1"><td>2025</td><td>1</td><td>General</td><td><a href="?expId=1">Uno</a></td><td></td><td></td><td></td></tr></table>
        <a rel="next" href="?page=2">Siguiente</a>'''
        second = '''<table><tr id="exp_1"><td>2025</td><td>1</td><td>General</td><td><a href="?expId=1">Uno</a></td><td></td><td></td><td></td></tr>
        <tr id="exp_2"><td>2024</td><td>1</td><td>Urbanismo</td><td><a href="?expId=2">Dos</a></td><td></td><td></td><td></td></tr></table>'''
        pages = {first_url: first, second_url: second}

        def fetch(url):
            return FakeResponse(url, pages[url])

        rows, page_count, truncated = _walk_listing_pages(first_url, fetch)
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["expediente_id"] for row in rows], ["1", "2"])


if __name__ == "__main__":
    unittest.main()
