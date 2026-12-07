import unittest

from municipio.adapters.pozo_canada import parse_detail, parse_page


def page(rows, current=1, total=2):
    options = "".join(f'<option value="{i-1}"{" selected" if i == current else ""}>Página {i} de {total}</option>' for i in range(1, total + 1))
    body = "".join(
        f'<tr class="clickable"><td><a href="anuncio.aspx?id={code}">Ver</a></td>'
        f'<td><span>{dates}</span></td><td>{title}</td></tr>'
        for code, dates, title in rows
    )
    return f'<form id="aspnetForm"><select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">{options}</select></form><table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr>{body}</table>'


class PozoCanadaParserTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_explicit_dates(self):
        rows, total = parse_page(page([("501", "03/04/2025 - 30/04/2025", "BANDO FIESTAS PATRONALES")]), "https://pozocanada.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(total, 2)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-pozo-canada-anuncio-501")
        self.assertEqual(rows[0]["titulo"], "BANDO FIESTAS PATRONALES")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-04-03")
        self.assertEqual(rows[0]["fecha_fin"], "2025-04-30")

    def test_parses_a_later_archive_page(self):
        later = page([("499", "01/04/2025 - 31/12/2025", "Anuncio de padrón municipal")], current=2)
        rows, total = parse_page(later, "https://pozocanada.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(total, 2)
        self.assertEqual(rows[0]["documento_id"], "499")
        self.assertEqual(rows[0]["url"], "https://pozocanada.sedipualba.es/tablondeanuncios/anuncio.aspx?id=499")

    def test_detail_preserves_attachments_and_stamp_date(self):
        html = """<main><p>Expuesto actualmente desde el día 04/04/2025</p>
        <h2>Convocatoria de subvenciones</h2><p>Código de anuncio: 501</p>
        <h3>Documentos del anuncio</h3><table><tr><td>Resolución de concesión</td>
        <td><a title="Descargar fichero adjunto" href="documento.aspx?id=88&amp;modo=guardar">PDF</a></td></tr></table>
        <p>Orden de publicación</p><p>Sello de tiempo 04/04/2025 09:30</p></main>"""
        record = parse_detail(html, "https://pozocanada.sedipualba.es/tablondeanuncios/anuncio.aspx?id=501")
        self.assertEqual(record["documento_id"], "501")
        self.assertEqual(record["fecha_sello_publicacion"], "2025-04-04")
        self.assertEqual(record["adjuntos"][0]["url"], "https://pozocanada.sedipualba.es/tablondeanuncios/documento.aspx?id=88&modo=guardar")
        self.assertIn("Resolución de concesión", record["adjuntos"][0]["titulo"])


if __name__ == "__main__":
    unittest.main()
