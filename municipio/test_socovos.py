import unittest
from unittest.mock import patch

from municipio.adapters.socovos import (
    BOARD_ARCHIVE,
    BOARD_CURRENT,
    MUNICIPAL_NOTICES,
    PAGE_SELECT,
    SocovosAyuntamientoAdapter,
    parse_board_list,
)


def listing(ids, pager=False, selected="0"):
    rows = "".join(
        f'<tbody><tr><td><a href="/tablondeanuncios/anuncio.aspx?id={ident}"><img alt="Notice {ident}"></a></td>'
        f'<td>02/01/2026 - 20/01/2026</td><td>Notice {ident}</td></tr></tbody>'
        for ident in ids
    )
    select = ""
    if pager:
        select = (f'<select name="{PAGE_SELECT}"><option value="0" {"selected" if selected == "0" else ""}>Página 1 de 2</option>'
                  f'<option value="1" {"selected" if selected == "1" else ""}>Página 2 de 2</option></select>')
    return f'<form id="aspnetForm"><input type="hidden" name="__VIEWSTATE" value="state">{select}<table class="gridview">{rows}</table></form>'


class Response:
    def __init__(self, text, url):
        self.text = text
        self.content = text.encode()
        self.url = url

    def raise_for_status(self):
        return None


class FakeSession:
    def __init__(self):
        self.headers = {}
        self.posts = []

    def get(self, url, **kwargs):
        if url == BOARD_CURRENT or url == BOARD_CURRENT + "?pub=false":
            return Response(listing(["10"]) if "pub=false" not in url else listing(["10", "11"], True), url)
        if "anuncio.aspx?id=" in url:
            ident = url.split("id=")[-1]
            return Response(f'<div class="contenido-conmenu-derecha"><div class="fechas-exposicion">Expuesto actualmente desde el día 02/01/2026</div><h2>Notice {ident}</h2><p>Details {ident}</p></div>', url)
        if url == MUNICIPAL_NOTICES:
            return Response('<main></main>', url)
        raise AssertionError(f"Unexpected GET: {url}")

    def post(self, url, data, **kwargs):
        self.posts.append((url, dict(data)))
        return Response(listing(["12"], True, selected="1"), url)


class SocovosParserTests(unittest.TestCase):
    def test_board_list_keeps_non_urban_notice_and_explicit_dates(self):
        rows = parse_board_list(listing(["456"]).replace("Notice 456", "BANDO DE CELEBRACIÓN DE FIESTAS"), BOARD_CURRENT)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "socovos-sedipualba-456")
        self.assertEqual(rows[0]["titulo"], "BANDO DE CELEBRACIÓN DE FIESTAS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-01-20")

    def test_reader_posts_through_all_archive_pages_and_unions_rows(self):
        fake = FakeSession()
        with patch("municipio.adapters.socovos.requests.Session", return_value=fake):
            result = SocovosAyuntamientoAdapter("socovos").read_anuncios("https://socovos.sedipualba.es/tablondeanuncios/")
        self.assertEqual(len(fake.posts), 1)
        self.assertEqual(fake.posts[0][0], BOARD_ARCHIVE)
        self.assertEqual(fake.posts[0][1]["__EVENTTARGET"], PAGE_SELECT)
        self.assertEqual({row["documento_id"] for row in result.anuncios if row.get("fuente") == "sedipualba"}, {"10", "11", "12"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
