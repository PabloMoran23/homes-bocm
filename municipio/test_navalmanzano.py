import unittest
from urllib.request import Request

from municipio.adapters.navalmanzano import parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://navalmanzano.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str = "06/12/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class NavalmanzanoAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        rows = parse_rows(_row("00000000-0000-0000-0000-000000000001", "BANDO MATANZAS DOMICILIARIAS"), BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO MATANZAS DOMICILIARIAS")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertTrue(rows[0]["url"].startswith("https://navalmanzano.sedelectronica.es/"))

    def test_shared_reader_follows_multiple_pages(self):
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000001", "Bando") + '</table>'
            "<a class=\"more_results\" onclick=\"wicketAjaxGet('/next', null)\">Mostrar más</a>"
        )
        second = '<ajax-response>' + _row("00000000-0000-0000-0000-000000000002", "Empleo") + '</ajax-response>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if request.full_url == BOARD else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(calls, [BOARD, "https://navalmanzano.sedelectronica.es/next"])

    def test_official_planning_inventory_record(self):
        source = (
            '<a href="https://navalmanzano.sedelectronica.es/preview-document/'
            '6d6ee544-ff28-4f7f-bc07-4f93c32c9216">'
            '40141 R NUM DOCUMENTACION CONTENIDA</a>'
        )
        records = parse_planning_inventory(source)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["codigo_ine"], "40141")
        self.assertIn("Normas Urbanísticas Municipales", records[0]["titulo"])


if __name__ == "__main__":
    unittest.main()
