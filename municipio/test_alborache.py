"""Deterministic tests for Alborache's Gestiona notice source."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id, title, category="General", date="03/02/2026"):
    return f'''<tr><td class="class_name"><a href="https://alborache.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td><td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento municipal</td><td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td><td class="class_dateFrom">{date}</td></tr>'''


class AlboracheBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        html = row("11111111-1111-4111-8111-111111111111", "Calendario fiscal", "Hacienda")
        [notice] = parse_rows(html, "https://alborache.sedelectronica.es/board/")
        self.assertEqual(notice["titulo"], "Calendario fiscal")
        self.assertEqual(notice["categoria"], "Hacienda")
        self.assertEqual(notice["fecha_publicacion"], "2026-02-03")
        self.assertEqual(notice["expediente"], "EXP-1")

    def test_reads_multiple_pages_and_deduplicates(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (row(first_id, "Aviso municipal") +
                 '<a class="more_results" onclick="wicketAjaxGet(\'/page2\')">Más</a>')
        second = '<ajax-response>' + row(first_id, "Aviso municipal") + row(second_id, "Otro anuncio") + '</ajax-response>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://alborache.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
