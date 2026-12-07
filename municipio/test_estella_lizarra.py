import unittest

from municipio.adapters.estella_lizarra import (
    ARCHIVE,
    BOARD,
    CURRENT,
    OLD_BOARD,
    RSS,
    EstellaLizarraAyuntamientoAdapter,
    parse_board_page,
    parse_detail,
    parse_planning,
)


def _row(identifier: int, title: str) -> str:
    return f'''<table class="tabla gridview"><tbody><tr>
      <td><a href="anuncio.aspx?id={identifier}" title="Haga clic aquí"><img alt="{title}"></a></td>
      <td>05/12/2026</td></tr></tbody></table>'''


class EstellaLizarraTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_page_link(self):
        html = _row(101, "Convocatoria de empleo público") + '<a rel="next" href="?page=2">Siguiente</a>'
        records, next_url = parse_board_page(html, CURRENT)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-05")
        self.assertEqual(next_url, CURRENT + "?page=2")

    def test_read_anuncios_follows_all_exposed_pages_and_unions_lists(self):
        page1 = _row(101, "Convocatoria de empleo público") + '<a rel="next" href="?page=2">Siguiente</a>'
        page2 = _row(102, "Aprobación de ordenanza")
        detail = lambda title: f'''<div id="contenido">Expuesto actualmente desde el día 04/12/2026
            {title} Código de anuncio: 101 Documentos del anuncio Sello de tiempo
            04/12/2026 10:30</div>'''
        feeds = {
            CURRENT: page1,
            CURRENT + "?page=2": page2,
            ARCHIVE: _row(103, "Ayuda municipal"),
            RSS: b'''<?xml version="1.0" encoding="UTF-8"?><rss><channel>
                <item><title>Aprobaci&#243;n de ordenanza</title><link>https://sedeelectronica.estella-lizarra.com/tablondeanuncios/anuncio.aspx?id=102</link><pubDate>Sat, 05 Dec 2026 00:00:00 GMT</pubDate></item>
                </channel></rss>''',
            OLD_BOARD: "<main></main>",
        }

        class Adapter(EstellaLizarraAyuntamientoAdapter):
            def _fetch(self, url):
                if url in feeds:
                    result = feeds[url]
                    return result.encode() if isinstance(result, str) else result
                identifier = url.rsplit("=", 1)[-1]
                return detail("Notice " + identifier).encode()

        result = Adapter("estella-lizarra").read_anuncios("https://example.test/board")
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 3)
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Convocatoria de empleo público", titles)
        self.assertIn("Aprobación de ordenanza", titles)

    def test_detail_captures_explicit_dates_and_attachment(self):
        html = '''<div id="contenido">Expuesto anteriormente desde el día 01/12/2026 al 04/12/2026
          Convocatoria de empleo Código de anuncio: 44 Documentos del anuncio
          <a href="documento.aspx?id=55&amp;modo=guardar">Bases</a> Sello de tiempo 01/12/2026 09:00</div>'''
        record = parse_detail(html, {"id": "x", "url": CURRENT + "anuncio.aspx?id=44", "titulo": "Convocatoria"})
        self.assertEqual(record["fecha_publicacion"], "2026-12-01")
        self.assertEqual(record["fecha_fin"], "2026-12-04")
        self.assertEqual(record["adjuntos"][0]["url"], BOARD + "documento.aspx?id=55&modo=guardar")

    def test_planning_inventory_keeps_documents_with_their_own_heading(self):
        html = '''<main><div class="contenido content mb-3">
          <p><strong>Plan especial del barrio</strong></p><ul><li><a href="/wp-content/uploads/plan.pdf">Memoria</a></li></ul>
          <p><strong>Otro proyecto</strong></p><ul><li><a href="/wp-content/uploads/otro.pdf">Normativa</a></li></ul>
        </div></main>'''
        rows = parse_planning(html)
        self.assertEqual([row["titulo"] for row in rows], ["Plan especial del barrio", "Otro proyecto"])
        self.assertEqual([len(row["documentos"]) for row in rows], [1, 1])


if __name__ == "__main__":
    unittest.main()
