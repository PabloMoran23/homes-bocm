"""Deterministic tests for Campanario's shared Gestiona notice reader."""
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento original</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">05/11/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class CampanarioBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_source_metadata(self):
        from municipio.gestiona_board import parse_rows

        doc_id = "11111111-1111-4111-8111-111111111111"
        rows = parse_rows(_row(doc_id, "Edicto de aprobación de ordenanza", "Normativa"),
                          "https://campanario.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Normativa")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento original")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-05")
        self.assertEqual(rows[0]["url"], "https://campanario.sedelectronica.es/preview-document/" + doc_id)

    def test_reads_a_second_page_and_finishes_without_truncation(self):
        ids = ["11111111-1111-4111-8111-111111111111", "22222222-2222-4222-8222-222222222222"]
        first = (_row(ids[0], "Aviso municipal", "Avisos") +
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/next\')">Más</a>')
        second = '<ajax-response>' + _row(ids[1], "Edicto fiscal", "Hacienda") + '</ajax-response>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board("https://campanario.sedelectronica.es/board/", fetch=fetch,
                            delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertIn("/next", calls[1])
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Avisos", "Hacienda"})


if __name__ == "__main__":
    unittest.main()
