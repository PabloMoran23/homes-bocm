import unittest

from municipio.adapters.coana import (
    CURRENT_HOST,
    CURRENT_BOARD,
    CoanaAyuntamientoAdapter,
    _current_rows,
    _legacy_rows,
)


class CoanaBoardParserTests(unittest.TestCase):
    def test_parses_non_urban_notice_without_filtering(self):
        html = '''<table><tr class="clickable">
          <td><a href="/tablondeanuncios/anuncio.aspx?id=81"><img alt="Oferta de empleo Operario" /></a></td>
          <td><span id="x_lblFecha">02/12/2026 - 31/12/2026</span></td><td>Oferta de empleo Operario</td>
        </tr></table>'''
        rows, next_page = _current_rows(html, CURRENT_BOARD)
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "coana-current-81")
        self.assertEqual(rows[0]["titulo"], "Oferta de empleo Operario")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")

    def test_follows_all_list_pages(self):
        first_url = CURRENT_BOARD
        second_url = "https://coana.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx?page=2"
        pages = {
            first_url: '''<table><tr class="clickable"><td><a href="anuncio.aspx?id=1"><img alt="Aviso municipal" /></a></td>
              <td><span>01/12/2026 - 08/12/2026</span></td><td>Aviso municipal</td></tr></table>
              <a rel="next" href="?page=2">Siguiente</a>''',
            second_url: '''<table><tr class="clickable"><td><a href="anuncio.aspx?id=2"><img alt="Norma municipal" /></a></td>
              <td><span>02/12/2026 - 09/12/2026</span></td><td>Norma municipal</td></tr></table>''',
        }
        adapter = CoanaAyuntamientoAdapter("coana", {"request_delay_s": 0})
        adapter._fetch = lambda url: pages[url]
        rows, pages_visited, truncated = adapter._list(first_url, _current_rows, CURRENT_HOST)
        self.assertEqual(pages_visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["1", "2"])

    def test_legacy_parser_keeps_older_board_notice(self):
        html = '''<table class="listaPublicaciones"><tr><td class="listaPublicacionesDescripcion">Aprobación ordenanza</td>
          <td class="listaPublicacionesFechaPublicacion">21/02/2025</td><td class="listaPublicacionesFechaFin"></td>
          <td><a href="/informacionpublica/infopublica_ver.action;jsessionid=abc?id=120870">Mostrar</a></td></tr></table>'''
        rows, _ = _legacy_rows(html, "https://coana.sede.e-ayuntamiento.es/action/infopublica?method=enter")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "coana-legacy-120870")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-02-21")
        self.assertNotIn("fecha_fin", rows[0])


if __name__ == "__main__":
    unittest.main()
