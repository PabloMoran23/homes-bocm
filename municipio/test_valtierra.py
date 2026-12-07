import unittest
from urllib.parse import parse_qs

from municipio.adapters.valtierra import (
    ARCHIVE_URL,
    ValtierraAyuntamientoAdapter,
    _parse_listing,
)


def listing(page_value: int, title: str, notice_id: int) -> str:
    choices = "".join(
        f'<option value="{n}"{" selected=\"selected\"" if n == page_value else ""}>Página {n + 1} de 2</option>'
        for n in range(2)
    )
    return f'''<html><body><form id="aspnetForm">
      <input type="hidden" name="__VIEWSTATE" value="state-{page_value}" />
      <input type="hidden" name="__EVENTVALIDATION" value="valid-{page_value}" />
      <select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios" name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{choices}</select>
      <table><tbody><tr><td><a href="https://sedeelectronica.valtierra.es/tablondeanuncios/anuncio.aspx?id={notice_id}">
      <img alt="{title}" /></a></td><td><span id="ctl00_ctl00_cphM_cph_repAnuncios_ctl00_lblFecha">04/03/2026 - 30/12/2026</span></td><td>{title}</td></tr></tbody></table>
      </form></body></html>'''


class ValtierraNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_documented_dates(self):
        html = listing(0, "Bando cobro de recibos de vados 2026", 28745)
        rows = _parse_listing(html, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando cobro de recibos de vados 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-30")
        self.assertTrue(rows[0]["url"].endswith("id=28745"))

    def test_archive_pagination_visits_every_page(self):
        pages = {0: listing(0, "Bando cobro de recibos", 100), 1: listing(1, "Aprobación de presupuesto", 101)}
        posted_values = []

        def fetch(request):
            if request.data:
                form = parse_qs(request.data.decode())
                selected = int(form["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"][0])
                posted_values.append(selected)
                return pages[selected]
            return pages[0]

        adapter = ValtierraAyuntamientoAdapter("valtierra", {"fetch": fetch, "request_delay_s": 0})
        rows, clicks, truncated = adapter._read_archive_pages()
        self.assertEqual([row["documento_id"] for row in rows], ["100", "101"])
        self.assertEqual(clicks, 1)
        self.assertEqual(posted_values, [1])
        self.assertFalse(truncated)


if __name__ == "__main__":
    unittest.main()
