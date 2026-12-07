import unittest

from municipio.adapters.lanaja import _read_archive_pages, _rows


def _page(number: int, last: bool = False) -> str:
    options = '<option selected="selected" value="0">Página 1 de 2</option><option value="1">Página 2 de 2</option>'
    if last:
        options = '<option selected="selected" value="1">Página 2 de 2</option>'
    return f'''<input type="hidden" name="__VIEWSTATE" value="state{number}" />
    <select id="ctl00_ctl00_cphM_cph_ddlPaginaAnuncios">{options}</select>
    <table><tr><td><a href="anuncio.aspx?id={100 + number}"><img alt="{('Anuncio de resultados' if number == 1 else 'Licitación obra calle Mayor')}" /></a></td>
    <td><span>02/01/2026 - 20/01/2026</span></td><td>Texto del anuncio</td></tr></table>'''


class LanajaParserTests(unittest.TestCase):
    def test_reads_all_archive_pages(self):
        calls = []

        def fetch(url, data):
            calls.append((url, data))
            return _page(1) if data is None else _page(2, last=True)

        pages, truncated = _read_archive_pages(fetch, "https://example.test/board/default.aspx?pub=false")
        self.assertEqual(len(pages), 2)
        self.assertFalse(truncated)
        self.assertEqual(len(calls), 2)
        self.assertIn(b"ddlPaginaAnuncios", calls[1][1])
        rows = [row for page in pages for row in _rows(page)]
        self.assertEqual([row["id"] for row in rows], ["lanaja-sedipualba-101", "lanaja-sedipualba-102"])
        self.assertEqual(rows[0]["titulo"], "Anuncio de resultados")

    def test_keeps_non_urbanism_notice_and_documented_dates(self):
        row = _rows(_page(1))[0]
        self.assertEqual(row["titulo"], "Anuncio de resultados")
        self.assertEqual(row["fecha_publicacion"], "2026-01-02")
        self.assertEqual(row["fecha_fin"], "2026-01-20")
        self.assertTrue(row["url"].startswith("https://"))


if __name__ == "__main__":
    unittest.main()
