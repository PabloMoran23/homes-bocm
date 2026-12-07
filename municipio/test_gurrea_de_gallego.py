import unittest

from municipio.adapters.gurrea_de_gallego import BOARD, parse_listing, read_board


def listing(ids, pages=1):
    options = "".join(f'<option value="{i}">Página {i+1} de {pages}</option>' for i in range(pages))
    rows = "".join(
        f'<tr class="clickable"><td><a href="https://gurreadegallego.sedipualba.es/tablondeanuncios/anuncio.aspx?id={i}"><img alt="Notice {i}"/></a></td><td>04/05/2026 - 20/05/2026</td><td>Notice {i}</td></tr>'
        for i in ids
    )
    return f'<form><select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select><input name="__VIEWSTATE" value="x"/>{rows}</form>'


class FakeResponse:
    url = BOARD
    def __init__(self, text): self.text = text
    def raise_for_status(self): pass


class FakeSession:
    def __init__(self): self.posts = 0
    def get(self, url, **kwargs):
        return FakeResponse(listing([1], 2) if "pub=false" not in url else listing([1], 2))
    def post(self, url, **kwargs):
        self.posts += 1
        return FakeResponse(listing([2], 2))


class GurreaBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_explicit_dates(self):
        rows, pages = parse_listing(listing([45]), BOARD)
        self.assertEqual(pages, 1)
        self.assertEqual(rows[0]["titulo"], "Notice 45")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-04")
        self.assertEqual(rows[0]["fecha_fin"], "2026-05-20")

    def test_visits_pagination_and_deduplicates_union(self):
        session = FakeSession()
        result = read_board(BOARD, session=session)
        self.assertEqual(session.posts, 2)  # second page of both active and archive lists
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"1", "2"})
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
