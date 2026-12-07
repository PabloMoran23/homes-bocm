import unittest

from municipio.adapters.fuentealbilla import BOARD, parse_list_page, read_board


def page(number, total, notice_id, title):
    options = "".join(f'<option value="{i}"{" selected=\"selected\"" if i == number - 1 else ""}>Página {i + 1} de {total}</option>' for i in range(total))
    return f'''<html><select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">{options}</select>
    <table class="tabla gridview"><tr><th>Fecha</th></tr><tr class="stop-click-propagation">
    <td><a href="https://fuentealbilla.sedipualba.es/tablondeanuncios/anuncio.aspx?id={notice_id}"><img alt="{title}"></a></td>
    <td>05/01/2026 - 20/01/2026</td><td>{title}</td></tr></table></html>'''


class FakeResponse:
    def __init__(self, text, url=BOARD):
        self.text, self.url = text, url
    def raise_for_status(self):
        pass


class FakeSession:
    def __init__(self):
        self.posts = []
    def get(self, url, **kwargs):
        if "anuncio.aspx" in url:
            return FakeResponse('<html><body>Notice</body></html>', url)
        return FakeResponse(page(1, 2, 101, "Ordenanza municipal"))
    def post(self, url, data, **kwargs):
        self.posts.append(data["ctl00$ctl00$cphM$cph$ddlPaginaAnuncios"])
        return FakeResponse(page(2, 2, 202, "Acta de pleno"))


class FuentealbillaTests(unittest.TestCase):
    def test_non_urban_notice_is_retained_and_dates_are_iso(self):
        rows, pages = parse_list_page(page(1, 1, 101, "Ordenanza municipal"))
        self.assertEqual(pages, 1)
        self.assertEqual(rows[0]["titulo"], "Ordenanza municipal")
        self.assertEqual(rows[0]["fecha_inicio_exposicion"], "2026-01-05")
        self.assertEqual(rows[0]["fecha_fin_exposicion"], "2026-01-20")

    def test_reads_all_published_archive_pages(self):
        session = FakeSession()
        result = read_board(BOARD, session=session)
        self.assertEqual(session.posts, ["1"])
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {"101", "202"})
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)


if __name__ == "__main__":
    unittest.main()
