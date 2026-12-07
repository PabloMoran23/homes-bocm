import unittest
from urllib.request import Request

from municipio.adapters.abla import parse_dipalme_view
from municipio.gestiona_board import parse_rows, read_board


class AblaAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_parsed_without_filtering(self):
        page = '''<table><tr><td class="class_name">Convocatoria de empleo público</td>
        <td class="class_folderCode">RH/12</td><td class="class_folderName">Selección</td>
        <td class="class_boardCategory">Empleo Público</td>
        <td class="class_description">Bases de la convocatoria</td>
        <td class="class_dateFrom">06/12/2026</td>
        <a href="https://ayuntamientodeabla.sedelectronica.es/preview-document/12345678-1234-1234-1234-123456789abc">Documento</a>
        </tr></table>'''
        rows = parse_rows(page, "https://ayuntamientodeabla.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Empleo Público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")

    def test_dipalme_view_keeps_official_notice_url_and_category(self):
        page = '''<table><tr class="domino-viewentry"><td colspan="5"><b>Normas</b></td></tr>
        <tr class="domino-viewentry"><td><a href="/Servicios/Tablon/Tablon.nsf/abc/123?OpenDocument">Ordenanza</a></td></tr></table>'''
        row = parse_dipalme_view(page, "https://www.dipalme.org/list")
        self.assertEqual(row[0]["titulo"], "Ordenanza")
        self.assertEqual(row[0]["categoria"], "Normas")
        self.assertTrue(row[0]["url"].startswith("https://www.dipalme.org/"))

    def test_shared_gestione_reader_collects_multiple_pages(self):
        first = '''<table><tr><td class="class_name">Aviso plenario</td>
        <td class="class_boardCategory">Anuncios</td>
        <a href="https://ayuntamientodeabla.sedelectronica.es/preview-document/aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa">doc</a>
        </tr></table><a class="more_results" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = '''<table><tr><td class="class_name">Bases de empleo</td>
        <td class="class_boardCategory">Empleo Público</td>
        <a href="https://ayuntamientodeabla.sedelectronica.es/preview-document/bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb">doc</a>
        </tr></table>'''
        calls = []
        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second
        result = read_board("https://ayuntamientodeabla.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Bases de empleo")


if __name__ == "__main__":
    unittest.main()
