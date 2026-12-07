import unittest

from municipio.adapters.legutio import (
    BOARD_URL,
    BOARD_EU_URL,
    SEAT_URL,
    LegutioAyuntamientoAdapter,
    _read_sources,
    parse_municipal_archive,
    parse_seat_results,
)


def archive_page(title, path, next_href=None):
    next_link = f'<li class="pager__item--next"><a href="{next_href}">Siguiente</a></li>' if next_href else ""
    return f'''<html><h1><span>Bandos y anuncios</span></h1>
      <table><tbody><tr><td><a href="/sites/default/files/{path}">{title}</a></td></tr></tbody></table>
      <ul class="pager">{next_link}</ul></html>'''


class LegutioParserTests(unittest.TestCase):
    def test_archive_preserves_non_urbanism_notice_and_explicit_date(self):
        page = archive_page("Convocatoria de Pleno Extraordinario [26/03/2025]", "pleno.pdf")
        row = parse_municipal_archive(page)[0]
        self.assertEqual(row["titulo"], "Convocatoria de Pleno Extraordinario [26/03/2025]")
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["fecha_indicada"], "2025-03-26")
        self.assertEqual(row["url_documento"], "https://www.legutio.eus/sites/default/files/pleno.pdf")
        self.assertTrue(row["id"].startswith("legutio-web-"))
        basque = parse_municipal_archive(archive_page("BANDOA: Hautesle-errolda [2026/10/13]", "censo.pdf"), BOARD_EU_URL)[0]
        self.assertEqual(basque["fecha_indicada"], "2026-10-13")
        short_year = parse_municipal_archive(archive_page("BANDOA Jai batzordea [25-02-12]", "fiestas.pdf"), BOARD_EU_URL)[0]
        self.assertEqual(short_year["fecha_indicada"], "2025-02-12")

    def test_seat_keeps_category_procedure_expediente_and_dates(self):
        response = r'''<script>
          function cargarLista() {}
          listaJS[j] = ['84','3701/2026','','','Información pública','','29/11/2026 10:32','14/12/2026 23:59','','ADMINISTRACIÓN GENERAL','','',''];
          dHtml += "<a onclick=\"verDoc(131021);\">Publicación</a>";
        </script>'''
        row = parse_seat_results(response)[0]
        self.assertEqual(row["titulo"], "Información pública")
        self.assertNotIn("categoria", row)
        self.assertEqual(row["procedencia"], "ADMINISTRACIÓN GENERAL")
        self.assertEqual(row["expediente"], "3701/2026")
        self.assertEqual(row["fecha_publicacion"], "2026-11-29")
        self.assertEqual(row["fecha_fin"], "2026-12-14")
        self.assertIn("opcion=6&idDoc=131021", row["adjuntos"][0]["url"])

    def test_reader_follows_archive_pagination_and_unions_seat(self):
        first = archive_page("Modificación del planeamiento", "plan.pdf", "/es/ayuntamiento/bandos-y-anuncios?page=1")
        second = archive_page("BANDO: Censo electoral [29/02/2024]", "censo.pdf")
        basque = archive_page("Hiri antolakuntzaren aldaketa", "plan.pdf")
        seat = r'''<script>function cargarLista() {}
          listaJS[j] = ['900','EXP-1','','','Convocatoria de empleo público','','01/03/2024 10:00','','','ALCALDIA','','',''];
        </script>'''
        calls = []

        def fetch(url, data, referer):
            calls.append((url, data))
            if url == BOARD_URL:
                return first
            if url == BOARD_EU_URL:
                return basque
            if "page=1" in url:
                return second
            if url == SEAT_URL:
                return "<html>form</html>"
            if data is not None:
                return seat
            raise AssertionError(url)

        result = _read_sources(fetch)
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 4)
        self.assertEqual(result.anuncios[1]["fecha_indicada"], "2024-02-29")
        self.assertEqual(result.anuncios[2]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(result.anuncios[0]["titulos_alternativos"], ["Hiri antolakuntzaren aldaketa"])

    def test_planning_record_uses_published_document_links_without_dates(self):
        page = '''<h2>Planeamiento vigente</h2><p>NORMAS SUBSIDIARIAS DE PLANEAMIENTO</p>
          <h2>Nuevo PGOU</h2><a href="/files/avance.pdf">Avance de planeamiento</a>
          <a href="/files/die.pdf">Documento de inicio de evaluación ambiental</a>'''
        row = LegutioAyuntamientoAdapter.parse_planning(page)[0]
        self.assertIsNone(row["fecha_publicacion"])
        self.assertEqual(row["url_documento"], "https://www.legutio.eus/files/avance.pdf")
        self.assertEqual(row["documentos"][1]["url"], "https://www.legutio.eus/files/die.pdf")


if __name__ == "__main__":
    unittest.main()
