import unittest

from municipio.adapters.alcala_del_jucar import parse_list_page


def page(rows, current=1, total=2):
    body = "".join(
        f'<tbody><tr class="clickable"><td><a href="anuncio.aspx?id={i}">ver</a></td>'
        f'<td><span>{date}</span></td><td>{title}</td></tr></tbody>'
        for i, date, title in rows
    )
    return f'''<form><table>{body}</table><select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">
    <option selected="selected">Página {current} de {total}</option></select></form>'''


class AlcalaBoardParserTests(unittest.TestCase):
    def test_preserves_non_urbanism_notice_and_explicit_dates(self):
        records, pages = parse_list_page(page([(74354, "04/12/2026 - 31/12/2026", "RESOLUCION PROVISIONAL DE SUBVENCIONES")]))
        self.assertEqual(pages, 2)
        self.assertEqual(records[0]["id"], "sedipualba-02007-74354")
        self.assertEqual(records[0]["titulo"], "RESOLUCION PROVISIONAL DE SUBVENCIONES")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(records[0]["fecha_fin"], "2026-12-31")

    def test_reads_rows_from_each_pagination_page(self):
        first, total = parse_list_page(page([(1, "01/01/2026", "Oferta empleo")]))
        second, _ = parse_list_page(page([(2, "02/01/2026", "Aviso municipal")], current=2))
        self.assertEqual(total, 2)
        self.assertEqual([r["documento_id"] for r in first + second], ["1", "2"])


if __name__ == "__main__":
    unittest.main()
