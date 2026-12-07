import unittest

from municipio.adapters.lezuza import LezuzaAyuntamientoAdapter, parse_listing


def listing(page_no: int, total: int, notice_id: int, title: str) -> str:
    options = "".join(
        f'<option value="{idx}"{" selected=\"selected\"" if idx == page_no else ""}>Página {idx + 1} de {total}</option>'
        for idx in range(total)
    )
    return f'''<html><body>
      <form><input type="hidden" name="__VIEWSTATE" value="state-{page_no}">
      <select name="ctl00$ctl00$cphM$cph$ddlPaginaAnuncios">{options}</select>
      <table><tbody><tr><td><a href="https://lezuza.sedipualba.es/tablondeanuncios/anuncio.aspx?id={notice_id}"
      title="{title}"><img alt="{title}"></a></td><td>12/03/2026 - 20/03/2026</td><td>{title}</td></tr></tbody></table>
      </form></body></html>'''


class LezuzaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_not_filtered(self):
        html = listing(0, 1, 90001, "COMUNICACION PUNTO LIMPIO DICIEMBRE 2026")
        rows, pages = parse_listing(html)
        self.assertEqual(pages, 1)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "COMUNICACION PUNTO LIMPIO DICIEMBRE 2026")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-12")
        self.assertEqual(rows[0]["fecha_fin"], "2026-03-20")

    def test_archive_selector_visits_all_pages_and_deduplicates(self):
        first = listing(0, 2, 90001, "Aviso municipal")
        second = listing(1, 2, 90002, "Acta de pleno")

        def fake_fetch(url):
            if url.endswith("#page=2"):
                return second
            raise AssertionError(f"Unexpected fake request: {url}")

        adapter = LezuzaAyuntamientoAdapter("lezuza", {"fetch": fake_fetch})
        rows, clicks, failed = adapter._archive_pages(first, None)
        self.assertEqual(clicks, 1)
        self.assertFalse(failed)
        self.assertEqual({row["documento_id"] for row in rows}, {"90001", "90002"})


if __name__ == "__main__":
    unittest.main()
