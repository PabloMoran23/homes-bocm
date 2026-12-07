from __future__ import annotations

import unittest
from urllib.parse import urljoin

from municipio.adapters.gador import _read_sources, parse_notice


class GadorBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_published_category_and_procedure(self):
        page = '''<html><body>
        <table><tr><td>Ayuntamiento de Gádor</td><td>Publicado: <strong>08/08/2025</strong></td></tr></table>
        <p><b><font>Empleo Público - Oposición - CONVOCATORIA DE AUXILIAR ADMINISTRATIVO</font></b></p>
        <p>Plazo de presentación hasta 20/08/2025.</p>
        <table id="attachments"><tr><td><a href="/files/bases.pdf">bases.pdf</a></td></tr></table>
        </body></html>'''
        rec = parse_notice(page, "https://www.dipalme.org/notice/doc?OpenDocument")
        self.assertEqual(rec["titulo"], "CONVOCATORIA DE AUXILIAR ADMINISTRATIVO")
        self.assertEqual(rec["categoria"], "Empleo Público")
        self.assertEqual(rec["procedimiento"], "Oposición")
        self.assertEqual(rec["fecha_publicacion"], "2025-08-08")
        self.assertIn("2025-08-20", [item["fecha"] for item in rec["fechas_mencionadas"]])
        self.assertEqual(rec["adjuntos"], [{"nombre": "bases.pdf", "url": "https://www.dipalme.org/files/bases.pdf"}])
        self.assertTrue(rec["id"].startswith("dipalme-gador-"))

    def test_reads_all_listing_pages_and_deduplicates_document_ids(self):
        first = '''<td class="domino-view-nav-next"><a href="/board?OpenView&amp;Start=2">Next</a></td>
        <a href="/db/doc1?OpenDocument">Bando</a>'''
        second = '''<a href="/db/doc1?OpenDocument">Bando duplicado</a>
        <a href="/db/doc2?OpenDocument">Convocatoria de empleo</a>'''
        doc = '''<table><tr><td>Publicado: <strong>01/02/2025</strong></td></tr></table>
        <p><b><font>Alcaldía - Bando - Aviso de corte de agua</font></b></p>'''
        pages = {
            "https://example.test/board": first,
            "https://example.test/board?OpenView&Start=2": second,
            "https://example.test/db/doc1?OpenDocument": doc,
            "https://example.test/db/doc2?OpenDocument": doc.replace("doc1", "doc2"),
            # The archive is unavailable in this fixture and must mark a gap.
            "https://www.dipalme.org/Servicios/Tablon/tablonarchivado.nsf/VporEntidadCategoria?OpenView&Count=5000&RestrictToCategory=Ayuntamiento+de+Gador&id=04047": "Request Rejected",
        }
        calls = []

        def fake_fetch(url):
            calls.append(url)
            return pages[url]

        result = _read_sources("https://example.test/board", fake_fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 5)
        self.assertTrue(result.truncated)
        self.assertIn("https://example.test/board?OpenView&Start=2", calls)
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2025-02-01")


if __name__ == "__main__":
    unittest.main()
