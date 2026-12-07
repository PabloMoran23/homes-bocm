import unittest

from municipio.adapters.alpera import ARCHIVE, collect_pages, parse_notice_list


def page(rows, page_count=1):
    body = "".join(
        '<tr><td><a href="anuncio.aspx?id={}"><img alt="{}"></a></td>'
        '<td>02/01/2026 - 12/01/2026</td><td>{}</td></tr>'.format(i, title, title)
        for i, title in rows
    )
    options = "".join(f'<option value="{i}">Página {i + 1}</option>' for i in range(page_count))
    return f'<table>{body}</table><select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>'


class AlperaNoticeTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_documented_dates(self):
        html = page([(74335, "Bases selección empleo municipal")])
        rows, total = parse_notice_list(html)
        self.assertEqual(total, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases selección empleo municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-02")
        self.assertEqual(rows[0]["fecha_fin"], "2026-01-12")
        self.assertEqual(rows[0]["url"], "https://alpera.sedipualba.es/tablondeanuncios/anuncio.aspx?id=74335")

    def test_collects_and_deduplicates_multiple_pages(self):
        first = page([(10, "Bando limpieza solares")], page_count=2)
        second = page([(11, "Bases de empleo")], page_count=2)
        rows, visited, truncated = collect_pages(
            first, lambda index, _first: second, source_url=ARCHIVE
        )
        self.assertEqual(visited, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["documento_id"] for row in rows], ["10", "11"])


if __name__ == "__main__":
    unittest.main()
