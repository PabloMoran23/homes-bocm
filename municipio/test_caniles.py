"""Deterministic tests for the Caniles Gestiona notice board configuration."""
import unittest

from municipio.gestiona_board import parse_rows, read_board


def _row(doc: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<a href="/preview-document/' + doc + '"></a></tr>'
    )


class CanilesBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        html = _row("11111111-1111-1111-1111-111111111111", "Convocatoria de empleo", "Empleo Público")
        [notice] = parse_rows(html, "https://caniles.sedelectronica.es/board/")
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["expediente"], "EXP-1")

    def test_reads_all_pages_and_deduplicates(self):
        first = (
            '<table>' + _row("11111111-1111-1111-1111-111111111111", "Convocatoria empleo", "Empleo Público")
            + '</table><a class="more_results" id="more1" href="/next" '
            'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<ajax-response><component id="table"><![CDATA[' + _row(
            "22222222-2222-2222-2222-222222222222", "Ordenanza", "Normativa"
        ) + ']]></component></ajax-response>'
        responses = iter((first, second))
        result = read_board(
            "https://caniles.sedelectronica.es/board/", fetch=lambda request: next(responses),
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")


if __name__ == "__main__":
    unittest.main()
