from __future__ import annotations

import unittest

from municipio.adapters.gaucin import BOARD_URL, parse_board_page, read_board


def _row(record_id: str, published: str, title: str, description: str) -> str:
    return f'''<tr><td>{published}</td><td>{title}</td><td>Secretaría</td><td>{description}</td>
    <td><form><input name="ID" value="{record_id}"><input id="ID_TKN{record_id}" value="token"></form></td></tr>'''


class GaucinBoardTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_and_explicit_date(self):
        html = '<table class="grid">' + _row(
            "id-1", "18/11/2026", "CIFRAS ELECTORES CENSO ELECTORAL",
            "Cifras electores del 01-11-2025 al 01-10-2026"
        ) + "</table>"
        rows, next_url = parse_board_page(html)
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "CIFRAS ELECTORES CENSO ELECTORAL")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-18")
        self.assertEqual(rows[0]["periodo_desde"], "2025-11-01")
        self.assertEqual(rows[0]["periodo_hasta"], "2026-10-01")
        self.assertIsNone(rows[0]["categoria"])

    def test_follows_all_explicit_pages_and_deduplicates(self):
        first = ('<table class="grid">' + _row("same", "01/01/2025", "Primer aviso", "Uno")
                 + _row("other", "", "Aviso municipal general", "Dos")
                 + '</table><a rel="next" href="?page=2">Siguiente</a>')
        second = ('<table class="grid">' + _row("same", "01/01/2025", "Primer aviso", "Uno")
                  + _row("third", "26/10/2026", "Ordenanza", "Tres") + '</table>')
        pages = {BOARD_URL: first, "https://sede.malaga.es/gaucin/tablon-de-anuncios/?page=2": second}
        visited = []

        def fake_fetch(url):
            visited.append(url)
            return pages[url]

        result = read_board(BOARD_URL, fetch=fake_fetch)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 3)

    def test_detects_pagination_loop_as_truncated(self):
        page = '<table class="grid">' + _row("one", "", "Aviso", "Texto") + '</table>'
        page += '<a rel="next" href="/gaucin/tablon-de-anuncios/">Siguiente</a>'
        result = read_board(BOARD_URL, fetch=lambda _url: page)
        self.assertTrue(result.truncated)
        self.assertEqual(len(result.anuncios), 1)


if __name__ == "__main__":
    unittest.main()
