"""Deterministic contract tests for Montroi's shared Gestiona notice board."""
import unittest

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class MontroiBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_original_category(self):
        html = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111",
            "Convocatoria de empleo público",
            "Empleo",
        ) + '</table>'
        rows = parse_rows(html, "https://montroi.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertTrue(rows[0]["id"].startswith("gestiona-"))

    def test_reads_all_pages_without_subject_filter(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Ordenanza")
            + '</table><a class="more_results" '
            'onclick="wicketAjaxGet(\'/next?page=2\')">Mostrar más</a>'
        )
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222", "Oferta de empleo", "Empleo"
        ) + '</table>'
        pages = [first, second]

        def fetch(_request):
            return pages.pop(0)

        result = read_board(
            "https://montroi.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _delay: None,
            delay_s=0,
        )
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Ordenanza", "Oferta de empleo"])


if __name__ == "__main__":
    unittest.main()
