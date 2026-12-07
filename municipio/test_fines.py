import unittest

from municipio.adapters.fines import (
    parse_dipalme_page,
    parse_junta_planning_record,
    read_dipalme_list,
)


class FinesDiputacionBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_keeps_source_classification(self):
        page = '''<html><div class="right1"><span class="titulo">
          <a href="/Servicios/cmsdipro/index.nsf/tablon.xsp?p=Fines&amp;documentId=ABC123">Convocatoria de empleo</a>
          </span><p>Ayuntamiento de Fines - Secretaría -</p>
          <p>Empleo Público - Selección de personal - Bases</p></div></html>'''
        rows, next_page = parse_dipalme_page(page, "https://www.fines.es/list")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["procedimiento"], "Selección de personal - Bases")
        self.assertEqual(rows[0]["id"], "dipalme-fines-ABC123")

    def test_follows_all_pages_and_deduplicates_stable_document_ids(self):
        first = '''<a href="/Servicios/cmsdipro/index.nsf/tablon.xsp?p=Fines&amp;documentId=DOC1">Acta de pleno</a>
          <a href="?page=2">Siguiente</a>'''
        second = '''<a href="/Servicios/cmsdipro/index.nsf/tablon.xsp?p=Fines&amp;documentId=DOC1">Acta de pleno</a>
          <a href="/Servicios/cmsdipro/index.nsf/tablon.xsp?p=Fines&amp;documentId=DOC2">Bases de subvención</a>'''
        pages = {
            "https://www.fines.es/board": first,
            "https://www.fines.es/page2": second,
        }
        calls = []

        def fetch(url):
            calls.append(url)
            if url == "https://www.fines.es/board":
                # The production source uses an absolute Next link. Normalize
                # this fixture's relative link to the same exposed page URL.
                return pages[url].replace('href="?page=2"', 'href="/page2"')
            return pages[url]

        rows, count, truncated = read_dipalme_list(fetch, "https://www.fines.es/board")
        self.assertEqual(calls, ["https://www.fines.es/board", "https://www.fines.es/page2"])
        self.assertEqual(count, 2)
        self.assertFalse(truncated)
        self.assertEqual({row["id"] for row in rows}, {"dipalme-fines-DOC1", "dipalme-fines-DOC2"})

    def test_repeated_page_is_reported_as_truncated(self):
        page = '''<a href="/Servicios/cmsdipro/index.nsf/tablon.xsp?p=Fines&amp;documentId=DOC1">Acta</a>
          <a href="/board">Siguiente</a>'''
        rows, count, truncated = read_dipalme_list(lambda _url: page, "https://www.fines.es/board")
        self.assertEqual(len(rows), 1)
        self.assertEqual(count, 1)
        self.assertTrue(truncated)

    def test_junta_planning_record_requires_fines_expediente_and_keeps_dates(self):
        page = '''<html><table><tr><td>Órgano Tramitador</td><td>Delegación Territorial en Almería</td></tr>
        <tr><td>Actuación</td><td>Resolución de admisión a trámite de la EAE relativa al plan parcial de ordenación urbana de Fines</td></tr>
        <tr><td>Municipio</td><td>FINES</td></tr><tr><td>Fecha</td><td>20/02/2018</td></tr>
        <tr><td>Expediente</td><td>EAE/AL/023/17</td></tr>
        <tr><td>Admisión Trámite 20/02/2018</td><td><a href="/medioambiente/daepu/downloadFile/doc1">Documento</a></td></tr>
        <tr><td>Documento de Alcance 31/01/2019</td><td><a href="/medioambiente/daepu/downloadFile/doc2">Documento</a></td></tr></table></html>'''
        row = parse_junta_planning_record(page)
        self.assertEqual(row["expediente"], "EAE/AL/023/17")
        self.assertEqual(row["fecha_resolucion_admision"], "2018-02-20")
        self.assertEqual(row["fecha_resolucion_documento_alcance"], "2019-01-31")
        self.assertEqual(len(row["documentos"]), 2)
        self.assertIsNone(row["geometry"])


if __name__ == "__main__":
    unittest.main()
