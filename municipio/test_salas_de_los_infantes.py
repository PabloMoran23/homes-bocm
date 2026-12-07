import unittest
from urllib.request import Request

from municipio.adapters.salas_de_los_infantes import parse_planning_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class SalasDeLosInfantesTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_absolute_document_links(self):
        html = '<a href="/sites/default/files/plan.pdf">Modificación puntual de las Normas Subsidiarias</a>'
        rows, next_page = parse_planning_page(html, "https://www.salasdelosinfantes.net/ayuntamiento/reglamentos-y-ordenanzas")
        self.assertIsNone(next_page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://www.salasdelosinfantes.net/sites/default/files/plan.pdf")
        self.assertTrue(rows[0]["id"].startswith("salas-infantes-plan-"))

    def test_archive_pagination_is_exposed(self):
        html = '<a href="/ayuntamiento/reglamentos-y-ordenanzas?page=1">siguiente ›</a>'
        rows, next_page = parse_planning_page(html, "https://www.salasdelosinfantes.net/ayuntamiento/reglamentos-y-ordenanzas")
        self.assertEqual(rows, [])
        self.assertEqual(next_page, "https://www.salasdelosinfantes.net/ayuntamiento/reglamentos-y-ordenanzas?page=1")

    def test_shared_board_reader_captures_non_urbanism_and_paginates(self):
        board = "https://salasdelosinfantes.sedelectronica.es/board/"
        first = (
            '<table><tbody>' + _row("11111111-1111-1111-1111-111111111111", "Padrón de agua 2025", "Anuncios") +
            "</tbody></table><a class=\"more_results\" href=\"#\" onclick=\"wicketAjaxGet('/next')\">Mostrar más</a>"
        )
        second = '<table><tbody>' + _row("22222222-2222-2222-2222-222222222222", "Aprobación de plan parcial", "Urbanismo") + '</tbody></table>'
        responses = iter([first, second])
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[0]["titulo"], "Padrón de agua 2025")
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(len(requests), 2)


if __name__ == "__main__":
    unittest.main()
