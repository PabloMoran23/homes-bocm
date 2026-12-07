from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.puente_la_reina import (
    BOARD,
    PAGE_SELECT,
    PuenteLaReinaAdapter,
    parse_detail,
    parse_list,
)


def listing(code: str, title: str, date: str = "01/02/2026 - 20/02/2026", pages: int = 1, selected: int = 0) -> str:
    options = "".join(
        f'<option value="{idx}"{" selected=\"selected\"" if idx == selected else ""}>Página {idx + 1} de {pages}</option>'
        for idx in range(pages)
    )
    return f'''<html><title>Tablón de anuncios</title><form>
      <input type="hidden" name="__VIEWSTATE" value="test"/>
      <select name="{PAGE_SELECT}">{options}</select>
      <table><tr><th>Fecha</th><th>Anuncio</th></tr>
      <tr><td>{date}</td><td><a href="anuncio.aspx?id={code}">{title}</a></td></tr></table>
      </form></html>'''


def detail(code: str, title: str) -> str:
    return f'''<html><div>Expuesto anteriormente desde el día 01/02/2026 al 20/02/2026
      {title} Código de anuncio: {code}</div>
      <a href="documento.aspx?id=900{code}&amp;modo=guardar">PDF</a></html>'''


class FakeResponse:
    def __init__(self, text: str):
        self.text = text
        self.content = text.encode("utf-8")

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posts = []

    def get(self, url, timeout):
        if "anuncio.aspx" in url:
            code = url.split("id=")[-1]
            title = {"100": "Convocatoria de empleo", "200": "Bando de tráfico temporal"}[code]
            return FakeResponse(detail(code, title))
        if "pub=false" in url:
            return FakeResponse(listing("100", "Convocatoria de empleo", pages=2))
        if "tablon_rss.aspx" in url:
            return FakeResponse('''<?xml version="1.0"?><rss><channel><item>
              <title>Bando de tráfico temporal</title>
              <link>https://sedeelectronica.puentelareina.es/tablondeanuncios/anuncio.aspx?id=200</link>
              <pubDate>Sun, 01 Feb 2026 00:00:00 GMT</pubDate>
              </item></channel></rss>''')
        return FakeResponse(listing("200", "Bando de tráfico temporal"))

    def post(self, url, data, timeout):
        self.posts.append(data)
        self.asserted_page = data[PAGE_SELECT]
        return FakeResponse(listing("200", "Bando de tráfico temporal", pages=2, selected=1))


class PuenteLaReinaParserTests(unittest.TestCase):
    def test_list_parser_keeps_non_urbanism_notice_and_explicit_dates(self):
        rows = parse_list(listing("200", "Bando de tráfico temporal"))
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "sedipualba-pr31206-200")
        self.assertEqual(rows[0]["titulo"], "Bando de tráfico temporal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-02-01")
        self.assertEqual(rows[0]["fecha_fin"], "2026-02-20")

    def test_detail_parser_keeps_official_attachment(self):
        parsed = parse_detail(detail("200", "Bando de tráfico temporal"), BOARD)
        self.assertEqual(parsed["expediente"], "200")
        self.assertEqual(parsed["adjuntos"][0]["url"], "https://sedeelectronica.puentelareina.es/tablondeanuncios/documento.aspx?id=900200&modo=guardar")

    def test_reader_visits_every_archive_page_and_unions_all_subjects(self):
        session = FakeSession()
        with patch("municipio.adapters.puente_la_reina.requests.Session", return_value=session):
            result = PuenteLaReinaAdapter("puente-la-reina", config={}).read_anuncios(BOARD)
        self.assertEqual(session.asserted_page, "1")
        self.assertEqual(session.posts[0]["__EVENTTARGET"], PAGE_SELECT)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"100", "200"})
        self.assertTrue(any(row["titulo"] == "Bando de tráfico temporal" for row in result.anuncios))
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
