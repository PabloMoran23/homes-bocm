import unittest

from municipio.adapters.moclinejo import (
    MoclinejoAyuntamientoAdapter,
    parse_notice_page,
    parse_planning_page,
)


def notice(title, notice_id, date, description, unit="Padrón"):
    return f'''<tr>
      <td>FECHA: {date}</td><td>TÍTULO: {title}</td>
      <td>UNIDAD TRAMITADORA: {unit}</td><td>DESCRIPCIÓN: {description}</td>
      <td><form id="form_{notice_id}"><input name="ID" value="{notice_id}"></form></td>
    </tr>'''


class MoclinejoBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_explicit_date(self):
        page = '<table class="grid card-list-table"><tbody>' + notice(
            "Datos censo electoral", "record-1", "24/11/2026", "Datos censo electoral octubre 2026"
        ) + '</tbody></table>'
        rows, next_urls = parse_notice_page(page, "https://sede.malaga.es/moclinejo/tablon-de-anuncios/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Datos censo electoral")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(rows[0]["descripcion"], "Datos censo electoral octubre 2026")
        self.assertEqual(rows[0]["unidad_tramitadora"], "Padrón")
        self.assertEqual(next_urls, [])

    def test_collects_rows_across_explicit_pages(self):
        base = "https://sede.malaga.es/moclinejo/tablon-de-anuncios/"
        first = '<table class="card-list-table"><tbody>' + notice(
            "Datos censo", "record-1", "24/11/2026", "Censo"
        ) + '</tbody></table><nav class="pagination"><a rel="next" href="?page=2">Siguiente</a></nav>'
        second = '<table class="card-list-table"><tbody>' + notice(
            "Lista definitiva candidatos jurado", "record-2", "20/12/2024", "Lista jurado 2024-2026"
        ) + '</tbody></table>'
        first_rows, next_urls = parse_notice_page(first, base)
        second_rows, final_urls = parse_notice_page(second, next_urls[0])
        self.assertEqual([row["titulo"] for row in first_rows + second_rows], [
            "Datos censo", "Lista definitiva candidatos jurado"
        ])
        self.assertEqual(first_rows[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(second_rows[0]["fecha_publicacion"], "2024-12-20")
        self.assertEqual(final_urls, [])

    def test_reader_follows_all_public_pages_and_deduplicates(self):
        base = "https://sede.malaga.es/moclinejo/tablon-de-anuncios/"
        page_one = '<table class="card-list-table"><tbody>' + notice(
            "Datos censo", "record-1", "24/11/2026", "Censo"
        ) + '</tbody></table><nav class="pagination"><a rel="next" href="?page=2">Siguiente</a></nav>'
        page_two = '<table class="card-list-table"><tbody>' + notice(
            "Lista definitiva candidatos jurado", "record-2", "20/12/2024", "Lista jurado 2024-2026"
        ) + '</tbody></table>'

        class Response:
            def __init__(self, text, url):
                self.text = text
                self.url = url

            def raise_for_status(self):
                pass

        class Session:
            def __init__(self):
                self.pages = {base: page_one, base + "?page=2": page_two}
                self.visited = []

            def get(self, url, timeout):
                self.visited.append(url)
                return Response(self.pages[url], url)

        adapter = MoclinejoAyuntamientoAdapter()
        adapter.session = Session()
        result = adapter.read_anuncios(base)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["record-1", "record-2"])
        self.assertEqual(adapter.session.visited, [base, base + "?page=2"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_planning_record_requires_official_instrument_text(self):
        rows = parse_planning_page("Proyecto de Delimitación de Suelo Urbano de Moclinejo")
        self.assertEqual(rows[0]["codigo_ine"], "29071")
        self.assertEqual(rows[0]["fecha_publicacion"], "2009-04-22")
        with self.assertRaises(ValueError):
            parse_planning_page("Página no relacionada")


if __name__ == "__main__":
    unittest.main()
