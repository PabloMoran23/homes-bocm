import unittest
from unittest.mock import patch

from municipio.adapters.hijar import ARCHIVE_URL, HijarAyuntamientoAdapter, parse_list


def listing(ids, page_count=None):
    options = ""
    if page_count is not None:
        options = '<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">' + "".join(
            f'<option value="{n}">Página {n + 1} de {page_count}</option>' for n in range(page_count)
        ) + "</select>"
    rows = "".join(
        f'<tr class="clickable"><td><a href="anuncio.aspx?id={doc}">Ver</a></td>'
        f'<td><span>{date}</span></td><td>{title}</td></tr>'
        for doc, date, title in ids
    )
    return '<form><input type="hidden" name="__VIEWSTATE" value="test">' + options + rows + '</form>'


class Response:
    def __init__(self, text):
        self.text = text

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}

    def get(self, url, **kwargs):
        if "anuncio.aspx?id=" in url:
            return Response('<main>Expuesto actualmente desde el día 04/01/2026 Código de anuncio: 10 '
                            'Sello de tiempo 04/01/2026 10:30 <a href="documento.aspx?id=20">Bases</a></main>')
        if url.endswith("?pub=false"):
            return Response(listing([("10", "04/01/2026 - 20/01/2026", "Anuncio contratación")], 2))
        return Response(listing([("10", "04/01/2026 - 20/01/2026", "Anuncio contratación")]))

    def post(self, url, data, **kwargs):
        self.posted = data
        return Response(listing([("11", "05/01/2026 - 21/01/2026", "Bando de fiestas")], 2))


class HijarAdapterTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_and_dates(self):
        html = listing([("55", "02/06/2026 - 31/12/2026", "Oferta de empleo público")])
        records, page_count = parse_list(html, ARCHIVE_URL)
        self.assertIsNone(page_count)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["id"], "sedipualba-hijar-55")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-06-02")
        self.assertEqual(records[0]["fecha_fin"], "2026-12-31")
        self.assertIn("Oferta de empleo", records[0]["titulo"])

    def test_archive_pagination_and_deduplicated_union(self):
        with patch("municipio.adapters.hijar.requests.Session", FakeSession):
            adapter = HijarAyuntamientoAdapter("hijar", {"request_delay_s": 0})
            result = adapter.read_anuncios(ARCHIVE_URL)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"10", "11"})
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        bando = next(row for row in result.anuncios if row["documento_id"] == "11")
        self.assertEqual(bando["adjuntos"][0]["titulo"], "Bases")
        self.assertEqual(bando["fecha_publicacion"], "2026-01-04")


if __name__ == "__main__":
    unittest.main()
