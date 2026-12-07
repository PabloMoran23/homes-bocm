"""Deterministic parser and pagination tests for María's municipal notice feeds."""
import unittest

from municipio.adapters.maria import DIPALME_ACTIVE, MariaAyuntamientoAdapter, parse_detail, parse_list_page


PAGE_ONE = '''<!doctype html><table>
<tr class="domino-view-nav-next"><td><a href="?OpenView&amp;Start=next&amp;Count=2">Next</a></td></tr>
<tr class="domino-viewentry"><td><a href="/Servicios/Tablon/Tablon.nsf/91ce5e2bd0967392c1256a0e003d1007/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa?OpenDocument">Convocatoria de pleno</a></td></tr>
</table>'''
PAGE_TWO = '''<!doctype html><table>
<tr class="domino-viewentry"><td><a href="/Servicios/Tablon/Tablon.nsf/91ce5e2bd0967392c1256a0e003d1007/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb?OpenDocument">Anuncio de información pública</a></td></tr>
</table>'''
DETAILS = {
    "aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa": '''<html><body>
      <div>Ayuntamiento de María</div><div>Secretaría</div><div>Publicado:</div><div>05/11/2026</div>
      <div>Pleno - Convocatorias</div><div>Convocatoria de pleno</div><p>Sesión ordinaria del Pleno municipal.</p>
      <div>Adjunto</div><a href="/Servicios/Tablon/anexos.nsf/a/$file/convocatoria.pdf">Convocatoria</a>
    </body></html>''',
    "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb": '''<html><body>
      <div>Ayuntamiento de María</div><div>Secretaría</div><div>Publicado:</div><div>06/11/2026</div>
      <div>Empleo Público - Selección de personal</div><div>Proceso selectivo de auxiliar administrativo</div><p>Lista provisional de personas admitidas.</p>
      <div>Adjunto</div><a href="/Servicios/Tablon/anexos.nsf/b/$file/lista.pdf">Lista</a>
    </body></html>''',
}


class MariaNoticeTests(unittest.TestCase):
    def test_parse_detail_keeps_non_urbanism_category_date_and_attachment(self):
        item = {
            "document_id": "bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb",
            "titulo_lista": "Anuncio de información pública",
            "url": "https://www.maria.es/Servicios/Tablon/Tablon.nsf/view/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb?OpenDocument",
        }
        row = parse_detail(DETAILS[item["document_id"]], item["url"], item)
        self.assertEqual(row["categoria"], "Empleo Público - Selección de personal")
        self.assertEqual(row["fecha_publicacion"], "2026-11-06")
        self.assertEqual(row["titulo"], "Proceso selectivo de auxiliar administrativo")
        self.assertTrue(row["adjuntos"][0]["url"].startswith("https://www.maria.es/"))

    def test_read_dipalme_follows_multiple_pages_and_deduplicates(self):
        second = "https://www.maria.es/Servicios/Tablon/Tablon.nsf/VporEntidadCategoria?OpenView&Start=next&Count=2"
        detail_urls = {
            "a": "https://www.maria.es/Servicios/Tablon/Tablon.nsf/91ce5e2bd0967392c1256a0e003d1007/aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa?OpenDocument",
            "b": "https://www.maria.es/Servicios/Tablon/Tablon.nsf/91ce5e2bd0967392c1256a0e003d1007/bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb?OpenDocument",
        }
        pages = {
            DIPALME_ACTIVE: PAGE_ONE,
            second: PAGE_TWO,
            detail_urls["a"]: DETAILS["aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa"],
            detail_urls["b"]: DETAILS["bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb"],
        }
        adapter = MariaAyuntamientoAdapter("maria")
        adapter._get = lambda url: pages[url]
        rows, pages_visited, truncated = adapter._read_dipalme(DIPALME_ACTIVE, "dipalme")
        self.assertEqual(pages_visited, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        self.assertIn("maria-dipalme-aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa", {r["id"] for r in rows})
        employment = next(r for r in rows if r["categoria"].startswith("Empleo Público"))
        self.assertEqual(employment["fecha_publicacion"], "2026-11-06")

    def test_parse_list_page_keeps_absolute_document_urls_and_next_page(self):
        rows, next_page = parse_list_page(PAGE_ONE, DIPALME_ACTIVE)
        self.assertEqual(rows[0]["titulo_lista"], "Convocatoria de pleno")
        self.assertTrue(rows[0]["url"].startswith("https://www.maria.es/"))
        self.assertTrue(next_page.startswith("https://www.maria.es/"))


if __name__ == "__main__":
    unittest.main()
