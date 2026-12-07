import unittest
from urllib.parse import parse_qs, urlparse

from municipio.adapters.doneztebe import (
    ARCHIVE,
    BOARD,
    RSS,
    DoneztebeAyuntamientoAdapter,
    parse_detail,
    parse_listing,
)


def listing(notices, pages=("0",)):
    rows = "".join(
        '<tbody><tr><td><a href="{url}">detail</a></td><td><span>{dates}</span></td>'
        '<td>{title}</td></tr></tbody>'.format(**notice)
        for notice in notices
    )
    options = "".join(f'<option value="{page}">Page</option>' for page in pages)
    return (
        '<input type="hidden" name="__VIEWSTATE" value="state" />'
        '<input type="hidden" name="__EVENTVALIDATION" value="event" />'
        '<select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">' + options + '</select>'
        '<table class="tabla gridview">' + rows + '</table>'
    )


class DoneztebeTests(unittest.TestCase):
    def test_listing_dates_and_detail_metadata(self):
        page = listing([{
            "url": "https://sedeelectronica.doneztebe.es/tablondeanuncios/anuncio.aspx?id=7",
            "dates": "03/11/2026 - 15/12/2026", "title": "Aprobación inicial del plan especial",
        }])
        records, fields, indexes = parse_listing(page)
        self.assertEqual(records[0]["documento_id"], "7")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-11-03")
        self.assertEqual(records[0]["fecha_fin"], "2026-12-15")
        self.assertEqual(fields["__VIEWSTATE"], "state")
        self.assertEqual(indexes, ["0"])

        detail = '''<div id="leer"><div class="fechas-exposicion">Expuesto anteriormente desde el día 03/11/2026 al 15/12/2026</div>
        <h2>Aprobación inicial del plan especial</h2><span>Código de anuncio: 7</span>
        <div style="padding: 10px; background: #fff"><p>Plan especial independiente</p></div>
        <div class="adjunto-titulo">Memoria</div><a class="adjunto-descargar" href="documento.aspx?id=42&amp;modo=guardar">PDF</a></div>'''
        enriched = parse_detail(detail, records[0])
        self.assertEqual(enriched["codigo_anuncio"], "7")
        self.assertEqual(enriched["descripcion"], "Plan especial independiente")
        self.assertEqual(enriched["adjuntos"][0]["url"],
                         "https://sedeelectronica.doneztebe.es/tablondeanuncios/documento.aspx?id=42&modo=guardar")
        self.assertEqual(enriched["adjuntos"][0]["titulo"], "Memoria")

    def test_non_urban_notice_and_archive_pagination_union(self):
        current = listing([{
            "url": "https://sedeelectronica.doneztebe.es/tablondeanuncios/anuncio.aspx?id=10",
            "dates": "01/12/2026 - 31/12/2026", "title": "Aprobación inicial del plan especial",
        }])
        archive_first = listing([{
            "url": "https://sedeelectronica.doneztebe.es/tablondeanuncios/anuncio.aspx?id=10",
            "dates": "01/12/2026 - 31/12/2026", "title": "Aprobación inicial del plan especial",
        }], ("0", "1"))
        archive_second = listing([{
            "url": "https://sedeelectronica.doneztebe.es/tablondeanuncios/anuncio.aspx?id=11",
            "dates": "29/11/2026 - 15/12/2026", "title": "Lista de candidatos a jurado",
        }], ("0", "1"))
        detail = '<div id="leer"><h2>Lista de candidatos a jurado</h2><span>Código de anuncio: 11</span></div>'
        requests = []

        def fake_fetch(request):
            requests.append(request)
            url = request.full_url
            if url == BOARD:
                return current
            if url == ARCHIVE and request.data:
                form = parse_qs(request.data.decode())
                self.assertEqual(form["__EVENTTARGET"], ["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"])
                self.assertEqual(form["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"], ["1"])
                return archive_second
            if url == ARCHIVE:
                return archive_first
            if url == RSS:
                return '<rss version="2.0"><channel /></rss>'
            return detail

        result = DoneztebeAyuntamientoAdapter("doneztebe").read_anuncios(
            BOARD, fetch=fake_fetch, sleep=lambda _: None
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"10", "11"})
        self.assertEqual(next(row for row in result.anuncios if row["documento_id"] == "11")["titulo"],
                         "Lista de candidatos a jurado")
        self.assertTrue(any(request.data for request in requests))

    def test_rejects_non_municipal_listing_links(self):
        page = listing([{
            "url": "https://example.test/tablondeanuncios/anuncio.aspx?id=9",
            "dates": "01/01/2026 - 02/01/2026", "title": "Other host",
        }])
        rows, _, _ = parse_listing(page)
        # A foreign link cannot match the explicitly municipal href expression.
        self.assertEqual(rows, [])


if __name__ == "__main__":
    unittest.main()
