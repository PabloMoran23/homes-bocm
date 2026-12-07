import unittest
from pathlib import Path

from municipio.adapters.cangas_del_narcea import (
    ARCHIVE_ENTRY,
    CURRENT_BOARD,
    CURRENT_BOARD_FINAL,
    CURRENT_RSS,
    CangasDelNarceaAyuntamientoAdapter,
    parse_archive_page,
    parse_current_board,
    parse_planning_record,
)


class CangasParserTests(unittest.TestCase):
    def test_current_non_urban_notice_and_iso_dates(self):
        page = '''<table class="tabla gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>
        <tr><td></td><td>12/04/2026 - 20/04/2026</td><td><a href="anuncio.aspx?id=12">Bando fiestas patronales</a></td></tr></table>'''
        rows = parse_current_board(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando fiestas patronales")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-04-12")
        self.assertEqual(rows[0]["fecha_fin"], "2026-04-20")
        self.assertIn("anuncio.aspx?id=12", rows[0]["url"])

    def test_archive_keeps_original_procedure_and_explicit_publication_date(self):
        page = '''<a href="/informacionpublica/infopublica.action#l1378">02.- Subvenciones / Ayudas económicas</a>
        <div id="l1378"><table id="tabla1378"><tr><th>Título</th></tr>
        <tr><td class="listaPublicacionesDescripcion">Convocatoria de ayuda local</td>
        <td class="listaPublicacionesFechaPublicacion">07/02/2025</td>
        <td class="listaPublicacionesFechaFin"></td>
        <td><a href="/informacionpublica/infopublica_ver.action?id=99">Mostrar</a></td></tr></table></div>'''
        rows = parse_archive_page(page, "https://cangasdelnarcea.sede.e-ayuntamiento.es/informacionpublica/infopublica.action")
        self.assertEqual(rows[0]["categoria"], "02.- Subvenciones / Ayudas económicas")
        self.assertEqual(rows[0]["procedimiento"], rows[0]["categoria"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-07")

    def test_current_board_follows_explicit_next_page_and_unions_archive(self):
        first = '''<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>
        <tr><td></td><td>04/12/2026 - 29/12/2026</td><td><a href="anuncio.aspx?id=1">Bando cultural</a></td></tr></table>
        <a rel="next" href="?page=2">Siguiente</a>'''
        second = '''<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>
        <tr><td></td><td>04/12/2026 - 29/12/2026</td><td><a href="anuncio.aspx?id=2">Anuncio de obras</a></td></tr></table>'''
        entry = '''<a href="/informacionpublica/infopublica.action">Tablón municipal</a>'''
        archive = '''<a href="/informacionpublica/infopublica.action#l7">07.- Otros edictos municipales</a>
        <table id="tabla7"><tr><th>Título</th></tr><tr>
        <td class="listaPublicacionesDescripcion">Acta municipal</td>
        <td class="listaPublicacionesFechaPublicacion">01/01/2025</td><td class="listaPublicacionesFechaFin"></td>
        <td><a href="/informacionpublica/infopublica_ver.action?id=3">Mostrar</a></td></tr></table>'''
        details = '<html><body></body></html>'
        mapping = {
            CURRENT_BOARD: (first, CURRENT_BOARD_FINAL),
            "https://cangasdelnarcea.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?page=2": (second, "https://cangasdelnarcea.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?page=2"),
            CURRENT_RSS: ('''<rss><channel><item><title>Bando cultural</title><link>https://cangasdelnarcea.sedelectronica.e-ayuntamiento.es/tablondeanuncios/anuncio.aspx?id=1</link><pubDate>Fri, 04 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>''', CURRENT_RSS),
            ARCHIVE_ENTRY: (entry, ARCHIVE_ENTRY),
            "https://cangasdelnarcea.sede.e-ayuntamiento.es/informacionpublica/infopublica.action": (archive, "https://cangasdelnarcea.sede.e-ayuntamiento.es/informacionpublica/infopublica.action"),
        }
        class FixtureAdapter(CangasDelNarceaAyuntamientoAdapter):
            def _get(self, url):
                if url in mapping:
                    return mapping[url]
                return details, url
        adapter = FixtureAdapter("cangas-del-narcea")
        result = adapter.read_anuncios(CURRENT_BOARD)
        self.assertEqual(len(result.anuncios), 3, str(adapter.last_capture))
        self.assertFalse(result.truncated)
        self.assertTrue(any(row["titulo"] == "Bando cultural" for row in result.anuncios))
        self.assertTrue(any(row["titulo"] == "Acta municipal" for row in result.anuncios))

    def test_planning_record_is_verified_without_invented_coordinates(self):
        html = '''<html><body>Consultas Ámbito : Municipal Concejo : CANGAS DEL NARCEA
        Denominación : Normas Subsidiarias de Planeamiento Municipal de Cangas de Narcea - vigentes
        Expediente : C-0635/02 Estado : Vigente acuerdo aprobación definitiva : 26/06/2002
        publicación BOPA aprobación definitiva : 10/08/2002</body></html>'''
        row = parse_planning_record(html)[0]
        self.assertEqual(row["expediente"], "C-0635/02")
        self.assertIsNone(row["lat"])
        self.assertIsNone(row["geometry"])


if __name__ == "__main__":
    unittest.main()
