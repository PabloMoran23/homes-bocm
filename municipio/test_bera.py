import unittest

from municipio.adapters.bera import BOARD_URL, collect_pages, parse_detail, parse_listing, parse_rss, parse_siun_instrument


def listing(ids, page_options=("0", "1")):
    options = "".join(f'<option value="{p}">{p}</option>' for p in page_options)
    rows = "".join(
        f'<tr class="clickable"><td></td><td>2026/12/01 - 2026/12/11</td>'
        f'<td><a href="anuncio.aspx?id={i}">abrir</a>{" Título de aviso " + str(i)}</td></tr>'
        for i in ids
    )
    return f'<form><select name="ctl$ddlPaginaAnuncios">{options}</select></form><table class="tabla">{rows}</table>'


class BeraAdapterTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_and_dates(self):
        html = '''<form><select name="ctl$ddlPaginaAnuncios"><option value="0">1</option></select></form>
        <table class="tabla"><tr class="clickable"><td></td>
        <td>2026/11/26 - 2026/12/17</td><td><a href="anuncio.aspx?id=70001">abrir</a>
        CONCURSO-OPOSICIÓN: 2 plazas de personal de limpieza</td></tr></table>'''
        rows = parse_listing(html, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "bera-sedipualba-70001")
        self.assertIn("limpieza", rows[0]["titulo"])
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-26")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-17")

    def test_reads_all_exposed_pages_and_deduplicates(self):
        pages = {0: listing([70001]), 1: listing([70002, 70001])}
        rows, visited, truncated = collect_pages(lambda index: pages[index])
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual({row["id"] for row in rows}, {"bera-sedipualba-70001", "bera-sedipualba-70002"})

    def test_detail_keeps_attachment_links_and_explicit_stamp(self):
        base = parse_listing(listing([70001], ("0",)), BOARD_URL)[0]
        html = '''<span id="x_lblFechaHoraSello">2026/12/01 09:06</span>
        <div class="adjunto" data-clickable-url="documento.aspx?id=3"><div class="adjunto-titulo">Acta</div></div>'''
        result = parse_detail(html, base)
        self.assertEqual(result["fecha_publicacion"], "2026-12-01")
        self.assertEqual(result["adjuntos"][0]["titulo"], "Acta")
        self.assertEqual(result["adjuntos"][0]["url"], "https://sedeelectronica.bera.eus/tablondeanuncios/documento.aspx?id=3")

    def test_rss_is_parsed_as_a_deduplicable_official_notice(self):
        xml = b'''<rss><channel><item><title>Aviso</title>
        <link>https://sedeelectronica.bera.eus/tablondeanuncios/anuncio.aspx?id=70003</link>
        <pubDate>Tue, 01 Dec 2026 00:00:00 GMT</pubDate></item></channel></rss>'''
        rows = parse_rss(xml)
        self.assertEqual(rows[0]["id"], "bera-sedipualba-70003")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-01")

    def test_siun_preserves_original_instrument_and_procedure_metadata(self):
        row = parse_siun_instrument({
            "idInstrumento": 123,
            "denominacion": "MODIFICACIÓN PGM",
            "tipoInstrumento": "Modificación de Plan Municipal",
            "fechaDefinitiva": "2025-03-04T00:00:00",
            "vigencia": True,
            "anulado": False,
            "extinguido": False,
            "municipios": [{"denominacion": "BERA"}],
            "instrumentosDocumentos": [{"denominacion": "Memoria", "rutaFichero": "https://example.test/a.pdf"}],
            "tramites": [{"fecha": "2025-03-01T00:00:00", "fase": {"denominacion": "Inicial"},
                          "resolucion": {"denominacion": "Aprobación"}, "numBon": 12}],
        })
        self.assertEqual(row["id"], "bera-siun-123")
        self.assertEqual(row["tipo_instrumento"], "Modificación de Plan Municipal")
        self.assertEqual(row["fecha_aprob"], "2025-03-04")
        self.assertEqual(row["fases"][0]["numero_bon"], 12)
        self.assertEqual(row["documentos"][0]["url"], "https://example.test/a.pdf")


if __name__ == "__main__":
    unittest.main()
