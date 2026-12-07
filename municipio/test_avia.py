from __future__ import annotations

import unittest

from municipio.adapters.avia import BOARD_URL, parse_board_page, read_public_board


def _page(records: list[tuple[str, str]], next_href: str | None = None) -> str:
    rows = []
    for doc_id, title in records:
        rows.append(f'''<tr><td class="class_name"><a href="https://avia.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
        <td class="class_folderCode">EXP-1</td><td class="class_folderName">Secretaria General</td>
        <td class="class_boardCategory">Anuncis</td><td class="class_description">Publicació municipal</td>
        <td class="class_dateFrom">02/12/2026</td></tr>''')
    link = f'<a rel="next" href="{next_href}">Següent</a>' if next_href else ''
    return '<table class="AdvertisementBoardListPanel"><tbody>' + ''.join(rows) + '</tbody></table>' + link


class AviaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        markup = _page([("1234", "Convocatòria de personal")])
        rows, next_page, empty = parse_board_page(markup, BOARD_URL)
        self.assertEqual(next_page, None)
        self.assertFalse(empty)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Anuncis")
        self.assertEqual(rows[0]["procedimiento"], "Secretaria General")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-02")
        self.assertEqual(rows[0]["url"], "https://avia.eadministracio.cat/preview-document/1234")

    def test_follows_all_exposed_pages_and_deduplicates(self):
        first = _page([("a1", "Convocatòria"), ("same", "Avis")], "?page=2")
        second = _page([("same", "Avis"), ("b2", "Licitació")])
        pages = {BOARD_URL: first, "https://avia.eadministracio.cat/board?page=2": second}
        result = read_public_board(fetch=lambda url: pages[url], include_avisos=False)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_loop_is_reported_as_truncated(self):
        page = _page([("a1", "Convocatòria")], "?page=2")
        second = _page([("b2", "Avis")], "?page=2")
        pages = {BOARD_URL: page, "https://avia.eadministracio.cat/board?page=2": second}
        result = read_public_board(fetch=lambda url: pages[url], include_avisos=False)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
