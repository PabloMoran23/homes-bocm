import unittest

from municipio.adapters.horche import (
    ARCHIVE_URL,
    BOARD_URL,
    HorcheAyuntamientoAdapter,
    parse_archive_page,
    parse_board,
)


class HorcheParserTests(unittest.TestCase):
    def test_board_keeps_non_urban_notice_and_original_metadata(self):
        html = '''<table><tr><td class="class_name"><a title="Lista admitidos" href="/preview-document/uuid-1">Lista definitiva</a></td>
        <td class="class_folderCode">EXP-7</td><td class="class_folderName">Selección de personal</td>
        <td class="class_boardCategory">Empleo Público</td><td class="class_description">Admitidos</td>
        <td class="class_dateFrom">04/12/2026</td></tr></table>'''
        rows = parse_board(html)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Empleo Público")
        self.assertEqual(row["procedimiento"], "Selección de personal")
        self.assertEqual(row["expediente"], "EXP-7")
        self.assertEqual(row["fecha_publicacion"], "2026-12-04")
        self.assertEqual(row["url"], "https://horche.sedelectronica.es/preview-document/uuid-1")

    def test_archive_pagination_is_followed_and_union_is_returned(self):
        first_url = ARCHIVE_URL
        second_url = ARCHIVE_URL + "?b_start:int=20"
        board = '''<table><tr class="emptyRow"><td></td></tr></table>'''
        first = '''<table><tr><td><a class="contenttype-announcement" href="/ayuntamiento/anuncios/one">Aviso municipal</a></td><td>11/08/2025 10:30</td></tr></table>
        <a href="/ayuntamiento/anuncios?b_start:int=20">20 elementos siguientes</a>'''
        second = '''<table><tr><td><a class="contenttype-announcement" href="/ayuntamiento/anuncios/two">Pleno ordinario</a></td><td>21/06/2024 15:28</td></tr></table>'''
        detail_one = '<div id="content-core"><p>Texto del anuncio.</p></div>'
        detail_two = '<div id="content-core"><p>Texto del pleno.</p></div>'
        pages = {
            BOARD_URL: board,
            first_url: first,
            second_url: second,
            "https://www.horche.org/ayuntamiento/anuncios/one": detail_one,
            "https://www.horche.org/ayuntamiento/anuncios/two": detail_two,
        }
        adapter = HorcheAyuntamientoAdapter("horche", {"municipal_archive_url": ARCHIVE_URL}, "https://horche.sedelectronica.es")
        adapter._get = lambda url: pages[url]

        result = adapter.read_anuncios(BOARD_URL)

        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 3)  # board plus both archive pages
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Aviso municipal", "Pleno ordinario"})
        by_title = {row["titulo"]: row for row in result.anuncios}
        self.assertEqual(by_title["Aviso municipal"]["fecha_publicacion"], "2025-08-11")
        self.assertEqual(by_title["Pleno ordinario"]["descripcion"], "Texto del pleno.")

    def test_archive_page_exposes_next_page(self):
        markup = '<table><tr><td><a class="contenttype-announcement" href="/anuncios/x">X</a></td><td>01/02/2025</td></tr></table><a href="?b_start:int=20">20 elementos siguientes</a>'
        rows, next_page = parse_archive_page(markup, ARCHIVE_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(next_page, ARCHIVE_URL + "?b_start:int=20")


if __name__ == "__main__":
    unittest.main()
