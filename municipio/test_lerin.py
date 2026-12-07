"""Deterministic parser and pagination tests for Lerín's official board."""
import unittest
from unittest.mock import patch

from municipio.adapters.lerin import LerinAyuntamientoAdapter, parse_listing


def listing(ids_titles, pages=1):
    rows = "".join(
        '<tr class="clickable"><td><a href="/tablondeanuncios/anuncio.aspx?id={}"></a></td>'
        '<td>03/04/2025 - 17/04/2025</td><td>{}</td></tr>'.format(i, title)
        for i, title in ids_titles
    )
    options = "".join(f'<option value="{i}">Página {i + 1} de {pages}</option>' for i in range(pages))
    return (
        '<html><body>Anuncios publicados'
        '<select name="ctl00$ctl00$cphM$cph$ddlAño"><option value="2025">2025</option></select>'
        '<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">' + options + '</select>'
        '<table>' + rows + '</table></body></html>'
    )


class Response:
    def __init__(self, text, url):
        self.text, self.url = text, url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.page = 0

    def get(self, url, timeout):
        if "tablon_rss.aspx" in url:
            return Response(
                '<rss><channel><item><title>Corte de agua programado</title>'
                '<link>https://sedeelectronica.lerin.es/tablondeanuncios/anuncio.aspx?id=55</link>'
                '<pubDate>Thu, 03 Apr 2025 00:00:00 GMT</pubDate></item></channel></rss>', url
            )
        if "pub=false" in url:
            return Response(listing([], pages=1), url)
        if "anuncio.aspx?id=" in url:
            notice_id = url.rsplit("=", 1)[-1]
            detail = (
                f"<html><body>Código de anuncio: {notice_id} Documentos del anuncio "
                f"Notice {notice_id} <a href='/tablondeanuncios/documento.aspx?id=doc{notice_id}&modo=guardar'>PDF</a>"
                " Orden de publicación 03/04/2025</body></html>"
            )
            return Response(detail, url)
        return Response(listing([("55", "Corte de agua programado")]), url)

    def post(self, url, data, timeout):
        if data.get("__EVENTTARGET", "").endswith("ddlAño"):
            return Response(listing([], pages=1), url)
        if data.get("ctl00$ctl00$cphM$cph$btnBuscar"):
            return Response(listing([("56", "Convocatoria de empleo público")], pages=2), url)
        self.page += 1
        return Response(listing([("57", "Aviso de cierre de camino")], pages=2), url)


class LerinBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_explicit_dates(self):
        page = listing([("55", "Corte de agua programado")])
        records = parse_listing(page, "https://sedeelectronica.lerin.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Corte de agua programado")
        self.assertEqual(records[0]["fecha_publicacion"], "2025-04-03")
        self.assertEqual(records[0]["fecha_fin"], "2025-04-17")
        self.assertEqual(records[0]["id"], "lerin-sedipualba-55")

    def test_archive_pagination_collects_each_page_and_active_list(self):
        fake = FakeSession()
        with patch("municipio.adapters.lerin.requests.Session", return_value=fake):
            result = LerinAyuntamientoAdapter("lerin").read_anuncios(
                "https://sedeelectronica.lerin.es/tablondeanuncios/default.aspx"
            )
        titles = {row["titulo"] for row in result.anuncios}
        self.assertIn("Corte de agua programado", titles)
        self.assertIn("Convocatoria de empleo público", titles)
        self.assertIn("Aviso de cierre de camino", titles)
        self.assertEqual(len(result.anuncios), 3)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 5)


if __name__ == "__main__":
    unittest.main()
