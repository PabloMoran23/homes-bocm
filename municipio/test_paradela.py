import unittest

from municipio.adapters.paradela import (
    ParadelaAyuntamientoAdapter,
    SELECTION_ARCHIVE,
    read_selection_archive,
)
from municipio.gestiona_board import BoardResult, parse_rows, read_board


class ParadelaAdapterTests(unittest.TestCase):
    def test_gestiona_parser_keeps_non_urbanism_notice_and_explicit_date(self):
        page = '''
        <table><tr><td class="class_name">BANDO: CORTE DE AUGA</td>
        <td class="class_folderCode">AV-12/2026</td>
        <td class="class_folderName">Abastecemento</td>
        <td class="class_boardCategory">Anuncios</td>
        <td class="class_description">Aviso de interrupción do servizo</td>
        <td class="class_dateFrom">06/12/2026</td>
        <a href="/preview-document/12345678-1234-1234-1234-123456789012">PDF</a>
        </tr></table>'''
        rows = parse_rows(page, "https://paradela.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO: CORTE DE AUGA")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["expediente"], "AV-12/2026")

    def test_selection_archive_follows_all_exposed_pages_and_keeps_dates(self):
        first = '''<main><a href="/sites/default/files/acta.pdf">Acta proceso (04/11/2026)</a>
        <nav class="pager"><a href="?page=1">seguinte</a></nav></main>'''
        second = '''<main><a href="/sites/default/files/bases.pdf">Bases convocatoria</a></main>'''
        visited = []

        def fetch(url):
            visited.append(url)
            return first if "page=" not in url else second

        result = read_selection_archive(fetch=fetch)
        self.assertEqual(visited, [SELECTION_ARCHIVE, SELECTION_ARCHIVE + "?page=1"])
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        rows = {row["url"].rsplit("/", 1)[-1]: row for row in result.anuncios}
        self.assertEqual(rows["acta.pdf"]["fecha_publicacion"], "2026-11-04")
        self.assertIsNone(rows["bases.pdf"]["fecha_publicacion"])

    def test_shared_gestionea_reader_paginates_without_keyword_filtering(self):
        first = '''<tr><td class="class_name">BANDO VECINAL</td>
        <td class="class_dateFrom">01/01/2026</td></tr>
        <a class="more_results" id="more" href="/next" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = '''<tr><td class="class_name">APROBACIÓN DE CUENTAS</td>
        <td class="class_dateFrom">02/01/2026</td></tr>'''

        def fetch(request):
            return first if request.full_url.endswith("/board/") else second

        result = read_board("https://paradela.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["BANDO VECINAL", "APROBACIÓN DE CUENTAS"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_adapter_returns_deduplicated_union_of_board_and_archive(self):
        adapter = ParadelaAyuntamientoAdapter("paradela")
        board_row = {"id": "board-1", "titulo": "Same notice", "url": "https://example.test/board/1"}
        duplicate = {"id": "archive-1", "titulo": "Same notice", "url": "https://example.test/board/1"}
        extra = {"id": "archive-2", "titulo": "Other notice", "url": "https://example.test/other.pdf"}

        def board_reader(url):
            return BoardResult(url, [board_row], 0, False)

        def archive_reader():
            return BoardResult(SELECTION_ARCHIVE, [duplicate, extra], 2, False)

        result = adapter.read_anuncios("https://paradela.sedelectronica.es/board/", board_reader=board_reader,
                                       archive_reader=archive_reader)
        self.assertEqual([row["id"] for row in result.anuncios], ["board-1", "archive-2"])
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
