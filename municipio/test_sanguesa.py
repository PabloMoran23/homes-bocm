import unittest

from municipio.adapters.sanguesa import _archive_pages, _deduplicate, parse_notice_page


def _page(number, notice_id, title):
    options = "".join(
        f'<option value="{i}"{" selected=\"selected\"" if i == number else ""}>Página {i + 1} de 2</option>'
        for i in range(2)
    )
    return f'''<html><form><input type="hidden" name="__VIEWSTATE" value="state{number}">
    <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select></form>
    <table><tr><th>Fecha</th><th>Anuncio</th></tr><tr class="clickable">
    <td><span>{"12/03/2026 - 20/03/2026"}</span></td><td>{title}</td>
    <td><a href="https://sedeelectronica.sanguesa.es/tablondeanuncios/anuncio.aspx?id={notice_id}">Ver</a></td>
    </tr></table></html>'''


class SanguesaBoardParserTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _page(0, 123, "Convocatoria de empleo público")
        rows, _ = parse_notice_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertIn("id=123", rows[0]["url"])

    def test_archive_pagination_follows_every_page(self):
        first = _page(0, 123, "Convocatoria de empleo público")
        second = _page(1, 124, "Bando de fiestas")
        visited = []

        def fetch(url, body):
            visited.append(body.decode())
            self.assertIn("ddlPaginaAnuncios=1", body.decode())
            return second

        records, pages, truncated = _archive_pages(first, fetch, "https://example.test/board?pub=false")
        self.assertEqual(pages, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(records), 2)
        self.assertEqual(len(visited), 1)

    def test_same_notice_mirror_is_merged_with_both_urls(self):
        records = [
            {"id": "board-1", "fuente": "sedipualba", "url": "https://sede.test/a", "titulo": 'Parques Eólicos "As de guía 3", "Ballestrinque 3", "Carabela 3", "Carraca 3" y "Ballinger 3"', "adjuntos": []},
            {"id": "web-1", "fuente": "web_municipal_tablon", "url": "https://ayto.test/notice", "titulo": 'Proyecto: Parques Eólicos “As de guía 3”, “Ballestrinque 3”, “Carabela 3”, “Carraca 3” y “Ballinger 3”', "categoria": "Tablón"},
        ]
        merged = _deduplicate(records)
        self.assertEqual(len(merged), 1)
        self.assertEqual(set(merged[0]["fuentes_urls"]), {"https://sede.test/a", "https://ayto.test/notice"})
        self.assertEqual(merged[0]["categoria"], "Tablón")


if __name__ == "__main__":
    unittest.main()
