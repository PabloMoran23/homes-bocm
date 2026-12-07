import unittest

from municipio.adapters.teverga import TevergaAyuntamientoAdapter


class TevergaParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_captured(self):
        page = '''<table><tr>
          <td class="listaPublicacionesDescripcion">CONVOCATORIA DE EMPLEO</td>
          <td class="listaPublicacionesFechaPublicacion">04/02/2026</td>
          <td class="listaPublicacionesFechaFin">20/02/2026</td>
          <td class="listaPublicacionesMostrar"><a href="/informacionpublica/infopublica_ver.action?id=8821">Mostrar</a></td>
        </tr></table>'''
        row, = TevergaAyuntamientoAdapter.parse_legacy(page)
        self.assertEqual(row["titulo"], "CONVOCATORIA DE EMPLEO")
        self.assertEqual(row["fecha_publicacion"], "2026-02-04")
        self.assertEqual(row["fecha_fin"], "2026-02-20")
        self.assertEqual(row["id"], "teverga-legacy-8821")

    def test_union_of_multiple_archive_pages_deduplicates_by_official_id(self):
        page_one = '''<tr><td class="listaPublicacionesDescripcion">Aviso 1</td>
          <td class="listaPublicacionesFechaPublicacion">01/01/2026</td>
          <td class="listaPublicacionesFechaFin"></td>
          <td><a href="/informacionpublica/infopublica_ver.action?id=10">Mostrar</a></td></tr>'''
        page_two = '''<tr><td class="listaPublicacionesDescripcion">Aviso 2</td>
          <td class="listaPublicacionesFechaPublicacion">02/01/2026</td>
          <td class="listaPublicacionesFechaFin"></td>
          <td><a href="/informacionpublica/infopublica_ver.action?id=11">Mostrar</a></td></tr>
          <tr><td class="listaPublicacionesDescripcion">Aviso 1 repetido</td>
          <td class="listaPublicacionesFechaPublicacion">01/01/2026</td>
          <td class="listaPublicacionesFechaFin"></td>
          <td><a href="/informacionpublica/infopublica_ver.action?id=10">Mostrar</a></td></tr>'''
        rows = TevergaAyuntamientoAdapter.parse_legacy_pages([page_one, page_two])
        self.assertEqual([row["id"] for row in rows], ["teverga-legacy-10", "teverga-legacy-11"])

    def test_current_board_uses_stable_public_announcement_id(self):
        page = '''<table><tr class="clickable">
          <td><a href="/tablondeanuncios/anuncio.aspx?id=5564"><img alt="Oferta de empleo" /></a></td>
          <td>03/12/2026 - 31/12/2027</td><td>Oferta de empleo</td>
        </tr></table>'''
        row, = TevergaAyuntamientoAdapter.parse_current(page)
        self.assertEqual(row["titulo"], "Oferta de empleo")
        self.assertEqual(row["id"], "teverga-sedipualba-5564")
        self.assertEqual(row["fecha_publicacion"], "2026-12-03")
        self.assertEqual(row["fecha_fin"], "2027-12-31")

    def test_planning_record_keeps_documented_dates_and_official_link(self):
        page = '''<html><body><div>Ámbito : Municipal Concejo : TEVERGA
          Denominación : Plan General de Ordenación de Teverga - vigente
          Expediente : C-0314/06 Estado : Vigente
          publicación BOPA aprobación definitiva : 14/07/2007
          <a href="https://sede.asturias.es/bopa/2007/07/14/20070714Su1.pdf">14/07/2007</a>
          <a href="https://sigvisor.asturias.es/visorurbanismo/?id_instrumento=1815">Ver en mapa</a>
        </body></html>'''
        row, = TevergaAyuntamientoAdapter.parse_projects(page)
        self.assertEqual(row["fecha_publicacion"], "2007-07-14")
        self.assertEqual(row["url_documento"], "https://sede.asturias.es/bopa/2007/07/14/20070714Su1.pdf")


if __name__ == "__main__":
    unittest.main()
