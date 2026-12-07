import unittest
from urllib.request import Request

from municipio.adapters.leiro import LeiroAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(title: str, doc: str, date: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">Información</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc + '">Documento</a></td></tr>'
    )


class LeiroAdapterTests(unittest.TestCase):
    def test_planning_record_uses_verified_page_metadata(self):
        rows = LeiroAyuntamientoAdapter.parse_planning_page(
            "<main>LEIRO Planeamento PXOM 25/06/2012</main>"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_aprob"], "2012-06-25")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertTrue(rows[0]["url_documento"].startswith("https://"))

    def test_rejects_changed_planning_source(self):
        with self.assertRaises(ValueError):
            LeiroAyuntamientoAdapter.parse_planning_page("<main>Leiro</main>")

    def test_shared_board_reader_collects_nonurban_notice_across_pages(self):
        board = "https://leiro.sedelectronica.es/board/"
        uuid1 = "11111111-1111-4111-8111-111111111111"
        uuid2 = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>' + _row("Bando municipal sobre auga", uuid1, "01/02/2025") +
            '</tbody></table><a class="more_results" wicketAjaxGet("/board/more?x=1")>Mostrar más</a>'
        )
        second = '<table><tbody>' + _row("Contrato de servizo municipal", uuid2, "03/02/2025") + '</tbody></table>'
        requests = []

        def fake_fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board(board, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([r["titulo"] for r in result.anuncios], [
            "Bando municipal sobre auga", "Contrato de servizo municipal"
        ])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2025-02-01")
        self.assertTrue(all(r["url"].startswith("https://") for r in result.anuncios))


if __name__ == "__main__":
    unittest.main()
