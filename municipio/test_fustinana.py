import unittest

from municipio.adapters.fustinana import parse_notice_list, read_public_boards


def _list_page(notices, page_values=()):
    rows = []
    for notice_id, start, end, title in notices:
        rows.append(
            '<tbody><tr><td><a href="anuncio.aspx?id={}">Ver</a></td>'
            '<td>{} - {}</td><td>{}</td></tr></tbody>'.format(
                notice_id, start, end, title
            )
        )
    options = "".join(f'<option value="{value}">Página {int(value) + 1}</option>' for value in page_values)
    selector = (
        '<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">' + options + '</select>'
        if page_values else ""
    )
    return (
        '<html><body><form><input type="hidden" name="__VIEWSTATE" value="test">'
        '<table class="tabla">' + "".join(rows) + '</table>' + selector + '</form></body></html>'
    )


class _Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.archive_page = 0

    def get(self, url, **kwargs):
        if "anuncio.aspx?id=" in url:
            notice_id = url.split("id=")[-1]
            return _Response(
                '<html><h2>Notice {}</h2><p>Expuesto actualmente desde el día 04/01/2026</p>'
                '<h3>Documentos del anuncio</h3></html>'.format(notice_id)
            )
        if "pub=false" in url:
            self.archive_page = 0
            return _Response(_list_page([
                ("101", "04/01/2026", "10/01/2026", "BANDO RECOGIDA DE OLIVAS"),
                ("102", "05/01/2026", "11/01/2026", "CONVOCATORIA DE EMPLEO"),
            ], ("0", "1")))
        return _Response(_list_page([
            ("100", "03/01/2026", "09/01/2026", "APROBACIÓN DE ORDENANZA"),
            ("101", "04/01/2026", "10/01/2026", "BANDO RECOGIDA DE OLIVAS"),
        ]))

    def post(self, url, data, **kwargs):
        self.archive_page = int(data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"])
        return _Response(_list_page([
            ("103", "06/01/2026", "12/01/2026", "PLANEAMIENTO MUNICIPAL"),
            ("102", "05/01/2026", "11/01/2026", "CONVOCATORIA DE EMPLEO"),
        ], ("0", "1")))


class FustinanaBoardTests(unittest.TestCase):
    def test_list_parser_preserves_non_urbanism_notices_and_iso_dates(self):
        page = _list_page([
            ("7", "28/10/2026", "17/12/2026", "SINDICATO DE RIEGOS. CONVOCATORIA JUNTA GENERAL"),
        ])
        rows, pages = parse_notice_list(page, "https://fustinana.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(pages, [])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "SINDICATO DE RIEGOS. CONVOCATORIA JUNTA GENERAL")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-28")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-17")
        self.assertEqual(rows[0]["id"], "fustinana-sedipualba-7")

    def test_read_follows_all_archive_pages_and_deduplicates(self):
        result = read_public_boards(
            "https://fustinana.sedipualba.es/tablondeanuncios/default.aspx",
            session=_Session(), delay_s=0,
        )
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"100", "101", "102", "103"})
        non_urbanism = next(row for row in result.anuncios if row["documento_id"] == "101")
        self.assertEqual(non_urbanism["titulo"], "Notice 101")
        self.assertEqual(non_urbanism["fecha_publicacion"], "2026-01-04")


if __name__ == "__main__":
    unittest.main()
