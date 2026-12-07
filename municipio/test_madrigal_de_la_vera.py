import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://madrigaldelavera.sedelectronica.es/board/"


def notice(doc_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">05/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '"></a></tr>'
    )


class MadrigalBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice(self):
        page = '<table>' + notice(
            "1a2b3c4d-1111-2222-3333-444455556666",
            "Convocatoria de empleo público",
            "Empleo Público",
        ) + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo Público")
        self.assertEqual(result.anuncios[0]["titulo"], "Convocatoria de empleo público")
        self.assertFalse(result.truncated)

    def test_follows_multiple_board_pages(self):
        first = (
            '<table>' + notice("1a2b3c4d-1111-2222-3333-444455556666", "Aviso uno", "General") + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table>' + notice(
            "2a2b3c4d-1111-2222-3333-444455556666", "Anuncio dos", "Subvenciones"
        ) + '</table>'
        seen = []

        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Aviso uno", "Anuncio dos"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
