import unittest

from municipio.adapters.villafranca_de_los_caballeros import (
    MUNICIPAL_LIST_URL,
    parse_municipal_listing,
)


class VillafrancaNoticeParserTests(unittest.TestCase):
    def test_pagination_links_and_non_urbanism_notice_are_included(self):
        page_one = """
        <table><tbody><tr><td><a href="/ayuntamiento/tablón-de-anuncios/1-aviso-de-cierre">
        Aviso de cierre de instalaciones deportivas</a></td><td>12 Mayo 2025</td></tr></tbody></table>
        <nav class="pagination-wrapper"><nav class="pagination__wrapper">
        <a href="/ayuntamiento/tablón-de-anuncios?start=10">2</a></nav></nav>
        """
        page_two = """
        <table><tbody><tr><td><a href="/ayuntamiento/tablón-de-anuncios/2-ordenanza">
        Aprobación inicial de ordenanza</a></td><td>18 Mayo 2025</td></tr></tbody></table>
        <nav class="pagination-wrapper"><nav class="pagination__wrapper">
        <a href="/ayuntamiento/tablón-de-anuncios?start=0">1</a></nav></nav>
        """
        items_one, pages_one = parse_municipal_listing(page_one, MUNICIPAL_LIST_URL)
        items_two, _ = parse_municipal_listing(page_two, MUNICIPAL_LIST_URL + "?start=10")

        self.assertEqual(len(items_one), 1)
        self.assertEqual(items_one[0]["titulo"], "Aviso de cierre de instalaciones deportivas")
        self.assertEqual(items_one[0]["fecha_publicacion"], "2025-05-12")
        self.assertEqual(pages_one, [MUNICIPAL_LIST_URL.replace("%C3%B3", "ó") + "?start=10"])
        self.assertEqual(items_two[0]["categoria"], "Tablón de anuncios")
        self.assertEqual(items_two[0]["fecha_publicacion"], "2025-05-18")

    def test_notice_ids_are_stable_across_identical_source_rows(self):
        from municipio.adapters.villafranca_de_los_caballeros import _merge_records

        record = {"titulo": "Bando", "fecha_publicacion": "2025-01-03", "url": "https://example.test/a"}
        first = _merge_records([record])[0]
        second = _merge_records([dict(record)])[0]
        self.assertEqual(first["id"], second["id"])
        self.assertTrue(first["id"].startswith("villafranca-45187-"))

    def test_same_title_and_date_at_distinct_municipal_urls_are_not_dropped(self):
        from municipio.adapters.villafranca_de_los_caballeros import _merge_records

        rows = [
            {"titulo": "Aviso", "fecha_publicacion": "2025-01-03", "url": "https://example.test/a"},
            {"titulo": "Aviso", "fecha_publicacion": "2025-01-03", "url": "https://example.test/b"},
        ]
        self.assertEqual(len(_merge_records(rows)), 2)


if __name__ == "__main__":
    unittest.main()
