import unittest

from municipio.adapters.jaca import ARCHIVE, BOARD, RSS, JacaAyuntamientoAdapter, parse_detail, parse_listing


class JacaListingTests(unittest.TestCase):
    def test_listing_keeps_non_urbanism_notice_and_explicit_dates(self):
        page = '''<div><table><tbody><tr>
        <td><a href="anuncio.aspx?id=721"><img alt="Oferta de empleo" /></a></td>
        <td><span>02/03/2026 - 20/03/2026</span></td><td>Resultado del proceso selectivo de monitor</td>
        </tr></tbody></table></div>'''
        rows, pages = parse_listing(page, "https://jaca.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["documento_id"], "721")
        self.assertEqual(rows[0]["titulo"], "Resultado del proceso selectivo de monitor")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-03-20")

    def test_explicit_next_page_link_is_followable(self):
        page = '''<table><tbody><tr><td></td><td>03/04/2026 - 18/04/2026</td>
        <td><a href="anuncio.aspx?id=722">Ayuda municipal</a></td></tr></tbody></table>
        <a rel="next" href="default.aspx?pagina=2">Siguiente</a>'''
        rows, pages = parse_listing(page, "https://jaca.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(rows[0]["documento_id"], "722")
        self.assertEqual(pages, ["https://jaca.sedipualba.es/tablondeanuncios/default.aspx?pagina=2"])

    def test_detail_preserves_code_date_and_attachment(self):
        detail = '''<div class="fechas-exposicion">Expuesto actualmente desde el día 04/12/2026</div>
        <h2>Proceso selectivo</h2><span id="x_lblCodigo">Código de anuncio: 84418</span>
        <p>Resolución publicada por el Ayuntamiento.</p>
        <div class="adjunto" data-clickable-url="https://example.test/abrir">
        <div class="adjunto-titulo">Resolución</div><a class="adjunto-descargar" href="https://example.test/file.pdf"></a></div>'''
        row = parse_detail(detail)
        self.assertEqual(row["codigo_anuncio"], "84418")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["descripcion"], "Resolución publicada por el Ayuntamiento.")
        self.assertEqual(row["adjuntos"][0]["url"], "https://example.test/file.pdf")

    def test_reader_follows_pages_and_deduplicates_official_sources(self):
        def listing(code, title, next_page=""):
            suffix = f'<a rel="next" href="{next_page}">Siguiente</a>' if next_page else ""
            return (f'<h2>Anuncios publicados</h2><table><tbody><tr><td></td>'
                    f'<td>01/02/2026 - 20/02/2026</td><td><a href="anuncio.aspx?id={code}">{title}</a></td>'
                    f'</tr></tbody></table>{suffix}')

        page2 = BOARD + "?pagina=2"
        pages = {
            BOARD: listing("901", "Oferta cultural", page2),
            page2: listing("902", "Convocatoria de ayudas"),
            ARCHIVE: "<h2>Hist&#243;rico de anuncios</h2><table></table>",
            RSS: "<rss><channel></channel></rss>",
            "https://jaca.sedipualba.es/tablondeanuncios/anuncio.aspx?id=901":
                "<h2>Oferta cultural</h2><span id='x_lblCodigo'>Código de anuncio: 901</span>",
            "https://jaca.sedipualba.es/tablondeanuncios/anuncio.aspx?id=902":
                "<h2>Convocatoria de ayudas</h2><span id='x_lblCodigo'>Código de anuncio: 902</span>",
        }
        result = JacaAyuntamientoAdapter("jaca").read_anuncios(BOARD, fetch=pages.__getitem__)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"901", "902"})


if __name__ == "__main__":
    unittest.main()
