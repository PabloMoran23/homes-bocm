import unittest

from municipio.adapters.manon import (
    BOARD,
    ManonAyuntamientoAdapter,
    _page_numbers,
    enrich_notice,
    parse_listing,
)


class ManonNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_published_date(self):
        html = '''<div class="noticia"><h3><a title="ALCALDÍA" href="/sxc/es/informacion/tablon/2025/ANUNCIO_PROG_20250102090000001.html">ALCALDÍA</a></h3>
        <p class="fecha">02/01/2025</p><p>BANDO - AGUA POTABLE</p></div>'''
        rows = parse_listing(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO - AGUA POTABLE")
        self.assertEqual(rows[0]["categoria"], "ALCALDÍA")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-01-02")
        self.assertEqual(rows[0]["url"], "https://sede.manon.es/sxc/es/informacion/tablon/2025/ANUNCIO_PROG_20250102090000001.html")
        self.assertTrue(rows[0]["id"].startswith("manon-"))

    def test_list_pagination_and_deduplication_across_pages(self):
        first = '''<ul class="pagination"><li><a href="/sxc/es/informacion/tablon/index.html?page=1">1</a>
        <a href="/sxc/es/informacion/tablon/index.html?page=2">2</a></li></ul>
        <div class="noticia"><h3><a title="ALCALDÍA" href="/sxc/es/informacion/tablon/2025/ANUNCIO_PROG_20250102090000001.html">ALCALDÍA</a></h3><p class="fecha">02/01/2025</p><p>BANDO - AGUA POTABLE</p></div>'''
        second = '''<div class="noticia"><h3><a title="SECRETARÍA" href="/sxc/es/informacion/tablon/2024/ANUNCIO_PROG_20241201090000002.html">SECRETARÍA</a></h3><p class="fecha">01/12/2024</p><p>APROBACIÓN DE ORDENANZA</p></div>'''
        page_links = _page_numbers(first, BOARD)
        rows = parse_listing(first, BOARD) + parse_listing(second, page_links[1][1])
        by_id = {row["id"]: row for row in rows}
        self.assertEqual([number for number, _ in page_links], [1, 2])
        self.assertEqual(len(by_id), 2)
        self.assertEqual(by_id[next(iter(by_id))]["titulo"], "BANDO - AGUA POTABLE")
        self.assertIn("2024-12-01", [row["fecha_publicacion"] for row in by_id.values()])

    def test_detail_metadata_and_attachment_links(self):
        row = parse_listing('''<div class="noticia"><h3><a title="ALCALDÍA" href="/sxc/es/informacion/tablon/2025/ANUNCIO_PROG_20250102090000001.html">ALCALDÍA</a></h3><p class="fecha">02/01/2025</p><p>ANUNCIO</p></div>''')[0]
        detail = '''<div class="fondoContendor"><h2>ALCALDÍA</h2><p class="top40">BANDO - AGUA POTABLE</p>
        <p>EXP: 2025/E001/000001</p><p>Información sobre el corte temporal del suministro.</p>
        <a href="/sxc/export/sites/manon/recursos/downloads/Tablon/2025/anexo.pdf">Anexo (PDF)</a></div>'''
        enriched = enrich_notice(row, detail)
        self.assertEqual(enriched["expediente"], "2025/E001/000001")
        self.assertIn("corte temporal", enriched["descripcion"])
        self.assertEqual(enriched["adjuntos"][0]["url"], "https://sede.manon.es/sxc/export/sites/manon/recursos/downloads/Tablon/2025/anexo.pdf")

    def test_adapter_contract_has_dedicated_reader(self):
        adapter = ManonAyuntamientoAdapter("manon")
        self.assertTrue(callable(adapter.read_anuncios))


if __name__ == "__main__":
    unittest.main()
