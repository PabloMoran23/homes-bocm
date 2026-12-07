import unittest

from municipio.adapters.somiedo import (
    LEGACY_BOARD,
    LEGACY_EDICTOS,
    SomiedoAyuntamientoAdapter,
    parse_current_page,
    parse_legacy_page,
)


def current_row(identifier, date_range, title):
    return f'''<tbody><tr><td><a href="anuncio.aspx?id={identifier}">ver</a></td>
      <td>{date_range}</td><td>{title}</td></tr></tbody>'''


class SomiedoAdapterTests(unittest.TestCase):
    def test_parser_keeps_employment_notice_and_explicit_dates(self):
        markup = '<table class="gridview">' + current_row(
            "731", "03/12/2026 - 20/12/2026", "BANDO PLAN DE EMPLEO"
        ) + "</table>"
        rows, empty = parse_current_page(
            markup, "https://somiedo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
        )
        self.assertFalse(empty)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO PLAN DE EMPLEO")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-20")

    def test_legacy_parser_preserves_other_administration_category(self):
        markup = '''<table class="listaPublicaciones" summary="Tabla con la Lista de Publicaciones para el Grupo 02.- Principado de Asturias">
        <tbody><tr><td>Información pública ambiental</td><td>04/04/2023</td><td></td>
        <td><a href="/informacionpublica/infopublica_ver.action?id=777">Mostrar</a></td></tr></tbody></table>'''
        rows, _ = parse_legacy_page(markup, LEGACY_BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Principado de Asturias")
        self.assertEqual(rows[0]["fecha_publicacion"], "2023-04-04")

    def test_reader_follows_multiple_pages_and_unions_official_lists(self):
        current = "https://somiedo.sedelectronica.e-ayuntamiento.es/tablondeanuncios/default.aspx"
        page2 = current + "?page=2"
        page1_html = '<table class="gridview">' + current_row(
            "701", "01/12/2026 - 10/12/2026", "BANDO DE EMPLEO"
        ) + f'</table><a rel="next" href="{page2}">Siguiente</a>'
        page2_html = '<table class="gridview">' + current_row(
            "702", "02/12/2026 - 12/12/2026", "APROBACIÓN DE ORDENANZA"
        ) + "</table>"
        legacy_html = '''<table class="listaPublicaciones" summary="Tabla con la Lista de Publicaciones para el Grupo 01.- Ayuntamiento de Somiedo">
        <tbody><tr><td>BASES GENERALES DE EMPLEO</td><td>19/01/2023</td><td></td><td>
        <a href="/informacionpublica/infopublica_ver.action?id=703">Mostrar</a></td></tr></tbody></table>'''
        empty_edictos = '<p class="mensaje">No se ha encontrado ninguna publicación para la búsqueda</p>'
        detail = '<main>Sello de tiempo 02/12/2026 10:00</main>'
        pages = {
            current: page1_html,
            page2: page2_html,
            LEGACY_BOARD: legacy_html,
            LEGACY_EDICTOS: empty_edictos,
            current.replace("default.aspx", "anuncio.aspx?id=701"): detail,
            current.replace("default.aspx", "anuncio.aspx?id=702"): detail,
            "https://somiedo.sede.e-ayuntamiento.es/informacionpublica/infopublica_ver.action?id=703":
                '<div>Título BASES GENERALES DE EMPLEO Fecha Publicación 19/01/2023</div>',
        }

        def fetch(url):
            if url not in pages:
                raise AssertionError(f"Unexpected source page: {url}")
            return pages[url]

        result = SomiedoAyuntamientoAdapter("somiedo").read_anuncios(current, fetch=fetch)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertEqual(len(result.anuncios), 3)
        self.assertIn("BANDO DE EMPLEO", titles)
        self.assertIn("APROBACIÓN DE ORDENANZA", titles)
        self.assertIn("BASES GENERALES DE EMPLEO", titles)
        self.assertFalse(result.truncated)
        self.assertGreaterEqual(result.clicks, 7)


if __name__ == "__main__":
    unittest.main()
