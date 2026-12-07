import unittest
from urllib.request import Request

from municipio.adapters.villamena import ARCHIVE_URL, parse_archive
from municipio.gestiona_board import read_board


class VillamenaAdapterTests(unittest.TestCase):
    def test_archive_keeps_non_urbanism_and_urbanism_entries(self):
        listing = """
        <p>Bolsa de trabajo de albañil y peón de albañil del Ayuntamiento de Villamena — 09-sep-2016 11:31:04</p>
        <p>Aprobación provisional PGOU 2015 — 07-ago-2015 9:47:38</p>
        <p>sin fecha, fuera del formato</p>
        """
        rows = parse_archive(listing)
        self.assertEqual(len(rows), 2)
        by_title = {row["titulo"]: row for row in rows}
        self.assertEqual(by_title["Bolsa de trabajo de albañil y peón de albañil del Ayuntamiento de Villamena"]["fecha_publicacion"], "2016-09-09")
        self.assertEqual(by_title["Aprobación provisional PGOU 2015"]["fecha_publicacion"], "2015-08-07")
        self.assertTrue(all(row["url"] == ARCHIVE_URL for row in rows))

    def test_shared_gestiona_reader_follows_next_page(self):
        first = '''<table><tr><td class="class_name">Anuncio vecinal</td>
        <td class="class_dateFrom">27/11/2026</td></tr>
        <a class="more_results" href="#" onclick="wicketAjaxGet('/board?ajax=2')">Más publicaciones</a></table>'''
        second = '''<table><tr><td class="class_name">Edicto de exposición pública</td>
        <td class="class_folderCode">44/2026</td></tr></table>'''
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board("https://villamena.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Anuncio vecinal", "Edicto de exposición pública"])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-27")


if __name__ == "__main__":
    unittest.main()
