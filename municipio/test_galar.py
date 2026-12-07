from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.galar import GalarAyuntamientoAdapter, parse_listing


BASE = "https://sedeelectronica.cendeadegalar.es/tablondeanuncios/"


def listing(
    ids: list[tuple[str, str, str, str]], pages: tuple[str, ...] = (), selected_page: str = "0"
) -> str:
    rows = "".join(
        f'<tr><td><a href="anuncio.aspx?id={doc_id}">ver</a></td>'
        f'<td>{publication} - {end}</td><td>{title}</td></tr>'
        for doc_id, title, publication, end in ids
    )
    options = "".join(
        f'<option value="{page}"{" selected=\"selected\"" if page == selected_page else ""}>Página</option>'
        for page in pages
    )
    return (
        '<form id="aspnetForm"><input type="hidden" name="__VIEWSTATE" value="v">'
        '<input type="hidden" name="__EVENTVALIDATION" value="e">'
        '<input type="text" name="ctl00$ctl00$cphM$cph$txtBuscar" value="">'
        '<select name="ctl00$ctl00$cphM$cph$ddlArea"><option selected value="">Todas</option></select>'
        + (f'<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>' if pages else "")
        + f"</form><table>{rows}</table>"
    )


def detail(title: str, doc_id: str) -> str:
    return (
        '<div id="contenido"><div class="fechas-exposicion">Expuesto actualmente desde el día 03/02/2026</div>'
        f'<h2>{title}</h2><p>Código de anuncio: {doc_id}</p>'
        '<div class="adjunto" data-clickable-url="documento.aspx?id=7&amp;modo=guardar">'
        '<div class="adjunto-titulo">Documento municipal</div></div>'
        '</div>'
    )


class _Response:
    def __init__(self, url: str, body: str, encoding: str = "utf-8"):
        self.url = url
        self.content = body.encode(encoding)
        self.encoding = encoding

    def raise_for_status(self):
        return None


class _Session:
    def __init__(self):
        self.get_calls: list[str] = []
        self.post_calls: list[tuple[str, str]] = []

    def get(self, url, **kwargs):
        self.get_calls.append(url)
        if url.endswith("default.aspx") and "pub=false" not in url:
            return _Response(url, listing([("11", "Bando de caminos rurales", "03/02/2026", "10/02/2026")]))
        if url.endswith("pub=false"):
            return _Response(url, listing([("11", "Bando de caminos rurales", "03/02/2026", "10/02/2026")], ("0", "1")))
        if "tablon_rss.aspx" in url:
            return _Response(url, """<?xml version="1.0"?><rss><channel><item><title>Bando de caminos rurales</title><link>https://sedeelectronica.cendeadegalar.es/tablondeanuncios/anuncio.aspx?id=11</link><pubDate>Tue, 03 Feb 2026 00:00:00 GMT</pubDate></item></channel></rss>""")
        if "anuncio.aspx?id=11" in url:
            return _Response(url, detail("Bando de caminos rurales", "11"))
        if "anuncio.aspx?id=12" in url:
            return _Response(url, detail("Aprobación de pista forestal", "12"))
        raise AssertionError(url)

    def post(self, url, data, **kwargs):
        self.post_calls.append((url, data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"]))
        return _Response(url, listing(
            [("12", "Aprobación de pista forestal", "01/02/2026", "05/02/2026")],
            ("0", "1"), selected_page="1",
        ))


class GalarAdapterTests(unittest.TestCase):
    def test_listing_preserves_non_urbanism_notice_and_dates(self):
        rows, _, _ = parse_listing(
            listing([("88", "Bando de contribución territorial", "04/11/2026", "10/12/2026")]),
            BASE + "default.aspx",
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando de contribución territorial")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-10")
        self.assertEqual(rows[0]["id"], "galar-sedipualba-88")

    def test_read_anuncios_paginates_and_deduplicates_union(self):
        fake_session = _Session()
        adapter = GalarAyuntamientoAdapter("galar")
        with patch("municipio.adapters.galar.requests.Session", return_value=fake_session):
            result = adapter.read_anuncios(BASE + "default.aspx")
        self.assertFalse(result.truncated)
        self.assertEqual({row["id"] for row in result.anuncios}, {
            "galar-sedipualba-11", "galar-sedipualba-12",
        })
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(fake_session.post_calls[0][1], "1")
        first = next(row for row in result.anuncios if row["id"].endswith("11"))
        self.assertEqual(first["fecha_publicacion"], "2026-02-03")
        self.assertEqual(first["adjuntos"][0]["titulo"], "Documento municipal")
        self.assertEqual(first["adjuntos"][0]["url"], BASE + "documento.aspx?id=7&modo=guardar")


if __name__ == "__main__":
    unittest.main()
