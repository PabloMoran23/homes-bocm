import unittest
from urllib.parse import urlparse

from municipio.adapters.valdecaballeros import (
    GESTIONA_BOARD,
    MUNICIPAL_BOARD,
    ValdecaballerosAyuntamientoAdapter,
    _merge_records,
    parse_archive_page,
    parse_atom_board,
    parse_notice_detail,
)
from municipio.gestiona_board import BoardResult


class FakeResponse:
    def __init__(self, url, text):
        self.url = url
        self.text = text

    def raise_for_status(self):
        return None


PAGE_1 = """
<ul class="link-list">
 <li><a class="abrirModal" href="ver.php?pag=500"><span class="opacity-25">03-05-2025</span>.<p></p>CONCURSO BARRA BAR SAN ISIDRO</a></li>
 <li><a class="abrirModal" href="ver.php?pag=499"><span class="opacity-25">02-05-2025</span>.<p></p>BASES BOLSA DE EMPLEO</a></li>
</ul><a href="/tablon.php?ini=2">Siguientes</a>
"""
PAGE_2 = """
<ul class="link-list"><li><a class="abrirModal" href="ver.php?pag=480"><span>19-04-2025</span>.<p></p>BANDO LIMPIEZA DE SOLARES</a></li></ul>
"""


class ValdecaballerosAdapterTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_absolute_links(self):
        rows, next_url = parse_archive_page(PAGE_1, MUNICIPAL_BOARD)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "CONCURSO BARRA BAR SAN ISIDRO")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-05-03")
        self.assertTrue(rows[0]["url"].startswith("https://valdecaballeros.es/"))
        self.assertEqual(next_url, "https://valdecaballeros.es/tablon.php?ini=2")

    def test_detail_extracts_description_and_attachment(self):
        html = "<main><h1>Aviso</h1><p>Texto oficial del anuncio.</p><a href='/repositorio/aviso.pdf'>Documento</a></main>"
        description, attachments = parse_notice_detail(html, "https://valdecaballeros.es/ver.php?pag=1")
        self.assertIn("Texto oficial del anuncio", description)
        self.assertEqual(attachments[0]["url"], "https://valdecaballeros.es/repositorio/aviso.pdf")

    def test_atom_channel_preserves_published_notice_and_document_link(self):
        feed = '''<feed xmlns="http://www.w3.org/2005/Atom">
          <entry><title>ANUNCIO DE FIESTA LOCAL</title>
            <id>tag:dip-badajoz.es,2025-05-01:500</id><updated>2025-05-01T10:00:00Z</updated>
            <link rel="alternate" href="https://valdecaballeros.es/ver_txt.php?pag=500"/>
            <content type="html">Actividad municipal pública</content>
          </entry></feed>'''
        rows = parse_atom_board(feed)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-05-01")
        self.assertEqual(rows[0]["url"], "https://valdecaballeros.es/ver_txt.php?pag=500")
        self.assertIn("Actividad municipal pública", rows[0]["descripcion"])

    def test_atom_and_archive_copy_deduplicate_by_document_id(self):
        rows = _merge_records([
            [{"id": "valdecaballeros-web-500", "fuente": "valdecaballeros_web", "titulo": "AVISO", "url": "https://valdecaballeros.es/ver.php?pag=500"}],
            [{"id": "valdecaballeros-web-500", "fuente": "valdecaballeros_atom", "titulo": "AVISO PUBLICADO", "url": "https://valdecaballeros.es/ver_txt.php?pag=500"}],
        ])
        self.assertEqual(len(rows), 1)
        self.assertEqual(set(rows[0]["urls_fuente"]), {"https://valdecaballeros.es/ver.php?pag=500", "https://valdecaballeros.es/ver_txt.php?pag=500"})
        self.assertEqual(rows[0]["titulos_fuente"]["valdecaballeros_atom"], "AVISO PUBLICADO")

    def test_reader_visits_multiple_archive_pages_and_unions_gestiona(self):
        pages = {
            MUNICIPAL_BOARD: PAGE_1,
            "https://valdecaballeros.es/tablon.php?ini=2": PAGE_2,
        }
        calls = []

        def fake_get(url, **kwargs):
            calls.append(url)
            parsed = urlparse(url)
            if parsed.path == "/tablon.php":
                return FakeResponse(url, pages[url])
            return FakeResponse(url, "<main><p>Texto del anuncio</p><a href='/docs/aviso.pdf'>PDF</a></main>")

        def fake_gest(url, **kwargs):
            self.assertEqual(url, GESTIONA_BOARD)
            return BoardResult(url, [{"id": "gestiona-a", "fuente": "gestiona", "titulo": "AVISO TABLÓN", "fecha_publicacion": "2025-05-01", "url": url}], 0, False)

        adapter = ValdecaballerosAyuntamientoAdapter("valdecaballeros", {"get": fake_get, "gestiona_read": fake_gest})
        result = adapter.read_anuncios(MUNICIPAL_BOARD)
        self.assertFalse(result.truncated)
        self.assertEqual(adapter.last_capture["archive_pages"], [MUNICIPAL_BOARD, "https://valdecaballeros.es/tablon.php?ini=2"])
        self.assertEqual(adapter.last_capture["archive_count"], 3)
        self.assertEqual(len(result.anuncios), 4)
        self.assertIn("CONCURSO BARRA BAR SAN ISIDRO", [row["titulo"] for row in result.anuncios])
        self.assertIn("https://valdecaballeros.es/tablon.php?ini=2", calls)
        self.assertTrue(all(row["id"] for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
