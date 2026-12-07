from __future__ import annotations

import unittest

from municipio.adapters.zierbena import _crawl_board, parse_board_page


def _page(number: int, title: str, doc: str, next_page: int | None, total: int = 2) -> str:
    pager = f'<a href="?page={next_page}">{next_page}</a>' if next_page else ""
    return f'''<html><body><div>Resultados {1 if number == 1 else 2} - {1 if number == 1 else 2} de {total}</div>
    <ul><li><a href="/es-ES/Ayuntamiento/Tablondeanuncios/Documents/{doc}.pdf">{title}</a></li></ul>
    {pager}</body></html>'''


class ZierbenaBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_source_date(self) -> None:
        html = _page(1, "Bando: Kantauri Fest 2026 (PDF 266KB)", "20260928-bando-kantauri-fest", 2)
        rows, pages, total = parse_board_page(html, "https://www.zierbena.net/board")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bando: Kantauri Fest 2026")
        self.assertEqual(rows[0]["fecha_documento"], "2026-09-28")
        self.assertEqual(pages, {2})
        self.assertEqual(total, 2)

    def test_crawler_visits_all_discovered_pages(self) -> None:
        responses = {
            "https://example.test/board": _page(1, "Oferta de empleo", "20260608-oferta-empleo", 2),
            "https://example.test/board?page=2": _page(2, "Bando: Kantauri Fest", "20260928-bando", None),
        }
        rows, visited, truncated, expected = _crawl_board(
            "https://example.test/board", fetch=responses.__getitem__
        )
        self.assertEqual(set(rows), {"20260608-oferta-empleo.pdf", "20260928-bando.pdf"})
        self.assertEqual(len(visited), 2)
        self.assertFalse(truncated)
        self.assertEqual(expected, 2)

    def test_crawler_marks_failed_page_as_truncated(self) -> None:
        def fetch(url: str) -> str:
            if "page=2" in url:
                raise OSError("temporary source failure")
            return _page(1, "Aviso municipal", "20260928-aviso", 2)

        rows, visited, truncated, expected = _crawl_board("https://example.test/board", fetch=fetch)
        self.assertEqual(len(rows), 1)
        self.assertEqual(len(visited), 2)
        self.assertTrue(truncated)
        self.assertEqual(expected, 2)


if __name__ == "__main__":
    unittest.main()
