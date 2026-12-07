import unittest

from municipio.adapters.gelves import BOARD_URL, crawl_board, parse_board_page


def _row(ref, title, origin, published, expiry, category="BANDO"):
    doc = f"/tablon-1.0/servlet/obtenerAnuncio?idAnuncio=ref-{ref}"
    cells = ["41044", ref, category, doc, "", title, origin, published, "C", f"permanent-{ref}", expiry, "", ""]
    return "<tr>" + "".join(f'<td class="hidden">{cell}</td>' if i < 5 or i in (8, 9) else f"<td>{cell}</td>" for i, cell in enumerate(cells)) + "</tr>"


def _page(rows, start, end, total, links=""):
    return (
        '<table id="row"><tbody>' + "".join(rows) + "</tbody></table>"
        f'<div>Registros: {total}, mostrando del {start} al {end}</div>{links}'
    )


class GelvesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_iso_dates(self):
        html = _page(
            [_row("310", "BASES DE AYUDAS MUNICIPALES", "SERVICIOS SOCIALES", "02/03/2026 09:14:00", "31/12/2026")],
            1, 1, 1,
        )
        records, links, total = parse_board_page(html, BOARD_URL)
        self.assertEqual(links, [])
        self.assertEqual(total, 1)
        self.assertEqual(len(records), 1)
        notice = records[0]
        self.assertEqual(notice["id"], "gelves-edict-41044-310")
        self.assertEqual(notice["titulo"], "BASES DE AYUDAS MUNICIPALES")
        self.assertEqual(notice["categoria"], "BANDO")
        self.assertEqual(notice["origen"], "SERVICIOS SOCIALES")
        self.assertEqual(notice["fecha_publicacion"], "2026-03-02")
        self.assertEqual(notice["fecha_fin"], "2026-12-31")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reader_visits_all_public_pages_and_returns_union(self):
        page2_url = "https://sede.ayuntamientodegelves.es/tablon-1.0/do/anuncio/listado?d-16544-p=2&ine=41044"
        page1 = _page(
            [_row("320", "APROBACIÓN DE AYUDA", "SERVICIOS SOCIALES", "03/03/2026", "31/12/2026")],
            1, 1, 2,
            f'<a title="Go to page 2" href="{page2_url}">2</a>',
        )
        page2 = _page(
            [_row("321", "ORDENANZA MUNICIPAL", "SECRETARIA", "04/03/2026", "31/12/2026")],
            2, 2, 2,
            '<a title="Go to page 1" href="?d-16544-p=1&amp;ine=41044">1</a>',
        )
        pages = {BOARD_URL: page1, page2_url: page2}
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = crawl_board(BOARD_URL, fetch)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual([row["id"] for row in result.anuncios], ["gelves-edict-41044-320", "gelves-edict-41044-321"])

    def test_failed_page_marks_capture_truncated_and_keeps_recovered_notice(self):
        page2_url = "https://sede.ayuntamientodegelves.es/tablon-1.0/do/anuncio/listado?d-16544-p=2&ine=41044"
        page1 = _page(
            [_row("330", "BANDO", "SECRETARIA", "05/03/2026", "31/12/2026")], 1, 1, 2,
            f'<a title="Go to page 2" href="{page2_url}">2</a>',
        )
        result = crawl_board(BOARD_URL, lambda url: page1 if url == BOARD_URL else (_ for _ in ()).throw(OSError("unavailable")))
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
