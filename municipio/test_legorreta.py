import unittest

from municipio.adapters.legorreta import (
    BOARD_URL,
    _next_page_post,
    parse_archive_page,
    parse_board_page,
)


class LegorretaAdapterTests(unittest.TestCase):
    def test_board_keeps_non_urbanism_notice_and_explicit_date(self):
        page = '''
        <div class="filecontent">
          <h3><a title="Convocatoria de subvenciones para el aprendizaje de euskara."
            href="/files/61/Tablon-de-anuncios/1502/Convocatoria-euskara">Convocatoria de subvenciones para el aprendizaje de euskara.</a></h3>
          <div class="file-desc">Ayudas municipales</div>
          <div class="file-dated"><span>Date added:</span> 03-08-2026</div>
        </div>
        <div class="filecontent">
          <h3><a title="Plano de detalle" href="/files/148/Plan/1288/Plano">Plano de detalle</a></h3>
        </div>
        '''
        rows = parse_board_page(page)
        self.assertEqual(len(rows), 2)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de subvenciones para el aprendizaje de euskara.")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-08-03")
        self.assertEqual(rows[0]["categoria"], "Tablón de anuncios")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.legorreta.eus/files/61/Tablon-de-anuncios/1502/Convocatoria-euskara")
        self.assertTrue(rows[0]["id"].startswith("legorreta-"))
        self.assertEqual(rows[1]["titulo"], "Plano de detalle")

    def test_archive_parser_and_webforms_pagination(self):
        page_one = '''
        <div id="ctl00_cphPrincipal_divResultados">
          <table id="ctl00_cphPrincipal_gvListadoDocumentos"><tbody>
            <tr><td>UE24/0001</td><td>Calendario de días festivos 2024</td>
              <td><a id="ctl00_cphPrincipal_gvListadoDocumentos_ctl02_hlnkDescargaDocumento"
                href="Descargar.aspx?data=abc"><span id="ctl00_cphPrincipal_gvListadoDocumentos_ctl02_lblArchivo">calendario.pdf</span></a></td></tr>
          </tbody></table>
        </div>
        <a id="ctl00_cphPrincipal_custPager_repBotonesPaginacion_ctl01_btnSetPagina"
          href="javascript:__doPostBack('ctl00$cphPrincipal$custPager$repBotonesPaginacion$ctl01$btnSetPagina','')">1</a>
        <a id="ctl00_cphPrincipal_custPager_repBotonesPaginacion_ctl02_btnSetPagina"
          href="javascript:__doPostBack('ctl00$cphPrincipal$custPager$repBotonesPaginacion$ctl02$btnSetPagina','')">2</a>
        '''
        page_two = '''
        <div id="ctl00_cphPrincipal_divResultados">
          <table id="ctl00_cphPrincipal_gvListadoDocumentos"><tbody>
            <tr><td>UE24/0002</td><td>Bando de cierre de calles</td>
              <td><a id="ctl00_cphPrincipal_gvListadoDocumentos_ctl02_hlnkDescargaDocumento"
                href="Descargar.aspx?data=def"><span id="ctl00_cphPrincipal_gvListadoDocumentos_ctl02_lblArchivo">bando.pdf</span></a></td></tr>
          </tbody></table>
        </div>
        <a id="ctl00_cphPrincipal_custPager_repBotonesPaginacion_ctl01_btnSetPagina"
          href="javascript:__doPostBack('ctl00$cphPrincipal$custPager$repBotonesPaginacion$ctl01$btnSetPagina','')">1</a>
        <a id="ctl00_cphPrincipal_custPager_repBotonesPaginacion_ctl02_btnSetPagina"
          href="javascript:__doPostBack('ctl00$cphPrincipal$custPager$repBotonesPaginacion$ctl02$btnSetPagina','')">2</a>
        '''
        archive_url = "https://udal.egoitza.gipuzkoa.eus/PortalV/7.00/DocsPublicos.aspx?t=66&entidad=52&y=2024"
        first = parse_archive_page(page_one, archive_url, year=2024)
        second = parse_archive_page(page_two, archive_url, year=2024)
        self.assertEqual(first[0]["expediente"], "UE24/0001")
        self.assertEqual(first[0]["titulo"], "Calendario de días festivos 2024")
        self.assertEqual(first[0]["fecha_publicacion"], None)
        self.assertEqual(second[0]["titulo"], "Bando de cierre de calles")
        next_page = _next_page_post(page_one, current_page=1)
        self.assertEqual(next_page[0], "ctl00$cphPrincipal$custPager$repBotonesPaginacion$ctl02$btnSetPagina")
        self.assertIsNone(_next_page_post(page_two, current_page=2))

    def test_board_url_is_official_https(self):
        self.assertEqual(BOARD_URL, "https://www.legorreta.eus/es/ayuntamiento/tablon-de-anuncios")

    def test_dropfiles_table_captures_employment_notice(self):
        page = '''
        <table class="mediaTable"><tbody><tr class="file">
          <td><a class="title" href="/files/29/Lan-eskaintza/968/seleccion-2023">Resultados de selección de peón (2023)</a></td>
          <td class="file_desc"></td>
        </tr></tbody></table>
        '''
        rows = parse_board_page(page, "https://www.legorreta.eus/es/ayuntamiento/oferta-laboral", "Oferta laboral")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Oferta laboral")
        self.assertEqual(rows[0]["titulo"], "Resultados de selección de peón (2023)")


if __name__ == "__main__":
    unittest.main()
