import unittest

from municipio.adapters.ezcaray import EzcarayAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_dateFrom">03/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class EzcarayAdapterTests(unittest.TestCase):
    def test_planning_page_produces_project_without_invented_dates(self):
        rows = EzcarayAyuntamientoAdapter.parse_projects(
            "Normas Subsidiarias. Plan General Municipal en fase de tramitación"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "26061")
        self.assertIsNone(rows[0]["fecha_publicacion"])

    def test_notice_parser_keeps_non_urbanism_subject_and_date(self):
        page = _row("11111111-1111-1111-1111-111111111111", "Número de electores noviembre 2026 Ezcaray")
        rows = __import__("municipio.gestiona_board", fromlist=["parse_rows"]).parse_rows(
            page, "https://ezcaray.sedelectronica.es/board/"
        )
        self.assertEqual(rows[0]["titulo"], "Número de electores noviembre 2026 Ezcaray")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")

    def test_shared_reader_visits_second_page(self):
        board = "https://ezcaray.sedelectronica.es/board/"
        first_id = "11111111-1111-1111-1111-111111111111"
        second_id = "22222222-2222-2222-2222-222222222222"
        first = (
            '<table><tbody>' + _row(first_id, "Aviso municipal") + '</tbody></table>'
            '<a class="more_results" href="/next" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<ajax-response><component id="rows"><![CDATA[' + _row(second_id, "Subvención municipal") + ']]></component></ajax-response>'
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(board, fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(requested[1], "https://ezcaray.sedelectronica.es/next")


if __name__ == "__main__":
    unittest.main()
