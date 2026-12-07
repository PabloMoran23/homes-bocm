import unittest

from municipio.adapters.busturia import _parse_category_page, _parse_detail_page, _parse_legacy_page


class BusturiaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        html = '''<div class="princiNews"><div class="CSPItemStyleContentContainer">
          <a class="CSPTituloAnuncioTablon" href="/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/20261116-anuncio-01.aspx">Convocatoria anual de subvención ordinaria</a>
          <div class="CSPItemStyleGroup">Remitente: Ayuntamiento de Busturia</div>
          <div class="CSPItemStyleGroup">Categoría: Ayudas y subvenciones</div>
          <div class="CSPItemStyleGroup">Tiempo de vigencia: 16/11/2026 - 07/12/2026</div>
          <div><a href="https://www.busturia.eus/TablonDocumentos/ayudas.pdf">Convocatoria (pdf)</a></div>
        </div></div>'''
        rows, next_pages, _ = _parse_category_page(html, "https://www.busturia.eus/es-ES/Ayuntamiento/tablonanuncios/ayuntamiento/Paginas/Otros.aspx")
        self.assertEqual(next_pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Ayudas y subvenciones")
        self.assertEqual(rows[0]["fecha_inicio_exposicion"], "2026-11-16")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-07")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.busturia.eus/TablonDocumentos/ayudas.pdf")

    def test_archive_pagination_is_discovered(self):
        html = '''<table class="linkitem item"><tr><td class="CSPFileName"><a href="https://www.busturia.eus/archivo/aviso.pdf" title="Anuncio municipal 05/06/2025 (PDF 100KB)">Anuncio municipal 05/06/2025 (PDF 100KB)</a></td></tr></table>
          <a href="/es-ES/Ayuntamiento/Tablon-Anuncios/Paginas/anuncios-2025.aspx?page=2">&gt;</a>'''
        rows, next_pages = _parse_legacy_page(html, "https://www.busturia.eus/es-ES/Ayuntamiento/Tablon-Anuncios/Paginas/anuncios-2025.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_mencionada"], "2025-06-05")
        self.assertEqual(next_pages, ["https://www.busturia.eus/es-ES/Ayuntamiento/Tablon-Anuncios/Paginas/anuncios-2025.aspx?page=2"])

    def test_notice_detail_keeps_signature_attachment(self):
        html = '''<div id="main-content"><a href="https://www.busturia.eus/TablonDocumentos/notice.pdf">Notice</a>
          <a href="https://www.busturia.eus/TablonFirmas/signed.pdf">signed copy</a></div>'''
        files = _parse_detail_page(html, "https://www.busturia.eus/notice.aspx")
        self.assertEqual([x["url"] for x in files], [
            "https://www.busturia.eus/TablonDocumentos/notice.pdf",
            "https://www.busturia.eus/TablonFirmas/signed.pdf",
        ])


if __name__ == "__main__":
    unittest.main()
