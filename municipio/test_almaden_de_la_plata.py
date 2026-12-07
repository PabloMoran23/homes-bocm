import unittest

from municipio.adapters.almaden_de_la_plata import (
    WEB_BOARD,
    _dedupe_union,
    parse_etablon,
    parse_municipal_page,
)


class MunicipalArchiveParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_page_links(self):
        html = '''<html><body>
          <div class="col-md-9"><h3 class="tiles"><a href="/es/ayuntamiento/tablon-de-anuncios/convocatoria-pleno/">Convocatoria de pleno ordinario</a></h3>
          <p><span class="date">04/12/2026 - 10/12/2026</span></p><p>Sesión ordinaria del Pleno municipal. Expediente no: 2026/BEM_01/000001</p></div>
          <a href="/es/ayuntamiento/tablon-de-anuncios/index.html?page=2">2</a>
        </body></html>'''
        records, pages = parse_municipal_page(html, WEB_BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de pleno ordinario")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(records[0]["fecha_fin"], "2026-12-10")
        self.assertEqual(records[0]["descripcion"], "Sesión ordinaria del Pleno municipal. Expediente no: 2026/BEM_01/000001")
        self.assertEqual(records[0]["expediente"], "2026/BEM_01/000001")
        self.assertEqual(pages, ["https://almadendelaplata.es/es/ayuntamiento/tablon-de-anuncios/index.html?page=2"])

    def test_archive_second_page_parses_records_without_filtering_categories(self):
        html = '''<div class="col-md-9"><h3 class="tiles"><a href="/es/ayuntamiento/tablon-de-anuncios/ordenanza/">Aprobación inicial de ordenanza fiscal</a></h3>
        <p><span class="date">01/12/2026 - 31/12/2026</span></p><p>Exposición pública y alegaciones.</p></div>'''
        records, _ = parse_municipal_page(html, WEB_BOARD + "index.html?page=2")
        self.assertEqual(len(records), 1)
        self.assertIn("ordenanza", records[0]["titulo"].lower())


class ElectronicBoardParserTests(unittest.TestCase):
    def test_keeps_original_category_procedure_and_nonplanning_notice(self):
        html = '''<div class="displaytag"><table id="row"><tbody><tr>
        <td>41009</td><td>701</td><td>CONVOCATORIAS DE PLENO</td>
        <td>/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=abc</td><td></td>
        <td>CONVOCATORIA DE PLENO ORDINARIO</td><td>SECRETARÍA</td><td>04/12/2026 10:15:00</td>
        <td>C</td><td>permanent-key</td><td>10/12/2026</td><td>digest</td><td></td>
        </tr></tbody></table><div>Registros: 1, mostrando todos [Nº Pág. &lt; | 1 | &gt;]</div></div>'''
        records, has_next = parse_etablon(html, "https://sede.almadendelaplata.es/tablon-1.0/do/entradaPublica?ine=41009")
        self.assertFalse(has_next)
        self.assertEqual(len(records), 1)
        row = records[0]
        self.assertEqual(row["categoria"], "CONVOCATORIAS DE PLENO")
        self.assertEqual(row["origen"], "SECRETARÍA")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["fecha_fin"], "2026-12-10")

    def test_union_deduplicates_mirrors_and_retains_both_sources(self):
        rows = [
            {"id": "one", "fuente_portal": "web_municipal", "fuente_url": WEB_BOARD, "url": WEB_BOARD + "aviso/", "titulo": "AVISO", "fecha_publicacion": "2026-12-04", "fecha_fin": "2026-12-10", "adjuntos": []},
            {"id": "two", "fuente_portal": "etablon_inpro", "fuente_url": "https://sede.almadendelaplata.es/", "url": "https://sede.almadendelaplata.es/aviso", "titulo": "aviso", "fecha_publicacion": "2026-12-04", "fecha_fin": "2026-12-10", "categoria": "ANUNCIOS", "adjuntos": ["https://sede.almadendelaplata.es/aviso"]},
        ]
        merged = _dedupe_union(rows)
        self.assertEqual(len(merged), 1)
        self.assertEqual(len(merged[0]["fuentes"]), 2)
        self.assertEqual(merged[0]["categoria"], "ANUNCIOS")
        self.assertEqual(merged[0]["adjuntos"], ["https://sede.almadendelaplata.es/aviso"])


if __name__ == "__main__":
    unittest.main()
