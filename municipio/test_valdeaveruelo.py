"""Deterministic tests for Valdeaveruelo's shared Gestiona board setup."""
import unittest

from municipio.adapters.valdeaveruelo import ValdeaverueloAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://valdeaveruelo.sedelectronica.es/board/"


def row(doc_id, title, category, published):
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}">Ver</a></td>
    <td class="class_boardCategory">{category}</td><td class="class_dateFrom">{published}</td></tr>'''


class ValdeaverueloBoardTests(unittest.TestCase):
    def test_non_urbanism_employment_notice_keeps_source_metadata(self):
        html = row(
            "11111111-1111-4111-8111-111111111111",
            "Bases de selección de personal temporal",
            "Empleo",
            "02/12/2026",
        )
        parsed = parse_rows(html, BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["categoria"], "Empleo")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-02")
        self.assertIn("/preview-document/11111111-1111-4111-8111-111111111111", parsed[0]["url"])

    def test_reader_follows_more_publications_and_collects_both_pages(self):
        first = (
            '<table><tbody>'
            + row("11111111-1111-4111-8111-111111111111", "Oferta de empleo", "Empleo", "02/12/2026")
            + """</tbody></table><a class="more_results" id="more" onclick="wicketAjaxGet('/next')">Más publicaciones</a>"""
        )
        second = (
            '<table><tbody>'
            + row("22222222-2222-4222-8222-222222222222", "Bando de limpieza", "Bandos", "01/12/2026")
            + "</tbody></table>"
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        adapter = ValdeaverueloAyuntamientoAdapter("valdeaveruelo", {"request_delay_s": 0})
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)
        self.assertEqual(adapter.read_anuncios.__name__, "read_anuncios")


if __name__ == "__main__":
    unittest.main()
