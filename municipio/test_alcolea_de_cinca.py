import unittest
from unittest.mock import patch

from bs4 import BeautifulSoup

from municipio.adapters.alcolea_de_cinca import (
    ARCHIVE, BOARD, PAGE_FIELD, YEAR_FIELD, AlcoleaDeCincaAyuntamientoAdapter,
    _page_count, iso_date, parse_listing,
)


class AlcoleaNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''<table class="gridview"><tr><th>Fecha</th><th>Área</th><th>Área nombre</th><th>Anuncio</th></tr>
        <tr><td>icono</td><td>16/10/2026 - 31/12/2026</td><td>Secretaría</td>
        <td><a href="anuncio.aspx?id=82136">Festivos locales 2027</a></td></tr></table>'''
        rows = parse_listing(page, "https://alcoleadecinca.sedipualba.es/tablondeanuncios/default.aspx")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Festivos locales 2027")
        self.assertEqual(rows[0]["categoria"], "Secretaría")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-16")
        self.assertEqual(rows[0]["fecha_fin"], "2026-12-31")

    def test_multiple_pages_are_exposed_and_each_page_parses(self):
        first = '''<select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">
        <option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option></select>
        <table class="gridview"><tr><td>icono</td><td>01/02/2025 - 10/02/2025</td><td>
        <a href="anuncio.aspx?id=100"><img alt="Aviso página uno"></a></td></tr></table>'''
        second = '''<table class="gridview"><tr><td>icono</td><td>03/02/2025 - 10/02/2025</td><td>
        <a href="anuncio.aspx?id=101"><img alt="Aviso página dos"></a></td></tr></table>'''
        self.assertEqual(_page_count(BeautifulSoup(first, "html.parser")), 2)
        source = "https://alcoleadecinca.sedipualba.es/tablondeanuncios/default.aspx?pub=false"
        combined = parse_listing(first, source, archived=True) + parse_listing(second, source, archived=True)
        self.assertEqual([row["documento_id"] for row in combined], ["100", "101"])
        self.assertTrue(all(row["archivado"] for row in combined))

    def test_reader_posts_to_the_second_archive_page(self):
        empty_active = '<table class="gridview"><tr><th>Fecha</th><th>Anuncio</th></tr></table>'
        page1 = f'''<select name="{YEAR_FIELD}"><option value="2025" selected>2025</option></select>
        <select name="{PAGE_FIELD}"><option value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option></select>
        <table class="gridview"><tr><td>icono</td><td>01/02/2025 - 10/02/2025</td>
        <td><a href="anuncio.aspx?id=200"><img alt="Convocatoria de empleo"></a></td></tr></table>'''
        page2 = '''<table class="gridview"><tr><td>icono</td><td>03/02/2025 - 10/02/2025</td>
        <td><a href="anuncio.aspx?id=201"><img alt="Aviso cultural"></a></td></tr></table>'''

        class Response:
            def __init__(self, text, url):
                self.text, self.url = text, url
            def raise_for_status(self):
                return None

        class Session:
            def __init__(self):
                self.headers = {}
                self.posts = []
            def get(self, url, **kwargs):
                if url == BOARD:
                    return Response(empty_active, BOARD)
                if url == ARCHIVE:
                    return Response(f'<select name="{YEAR_FIELD}"><option value="2025">2025</option></select>', ARCHIVE)
                if "anuncio.aspx?id=" in url:
                    return Response("detalle público", url)
                raise AssertionError(url)
            def post(self, url, data, **kwargs):
                self.posts.append(data.copy())
                return Response(page1 if PAGE_FIELD not in data else page2, ARCHIVE)

        session = Session()
        with patch("municipio.adapters.alcolea_de_cinca.requests.Session", return_value=session):
            result = AlcoleaDeCincaAyuntamientoAdapter().read_anuncios(BOARD)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["200", "201"])
        self.assertEqual(result.clicks, 2)
        self.assertEqual(session.posts[-1][PAGE_FIELD], "1")

    def test_invalid_or_missing_dates_are_not_invented(self):
        self.assertIsNone(iso_date("31/02/2025"))
        self.assertIsNone(iso_date("sin fecha"))


if __name__ == "__main__":
    unittest.main()
