import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://ayuntamientoolza.sedelectronica.es/board/"


def row(doc_id, title, expediente):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{expediente}</td>
    <td class="class_folderName">Procedimiento general</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">01/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class CendeaDeOlzaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata(self):
        page = row("11111111-1111-1111-1111-111111111111", "Edicto de notificación", "933/2026")
        notice, = parse_rows(page, BOARD)
        self.assertEqual(notice["titulo"], "Edicto de notificación")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Procedimiento general")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertIn("ayuntamientoolza.sedelectronica.es", notice["url"])

    def test_multiple_pages_are_unioned(self):
        first = (row("11111111-1111-1111-1111-111111111111", "Notice one", "1/2026")
                 + '<a class="more_results" id="more" href="#" '
                 + 'onclick="wicketAjaxGet(\'../?page-token\')">Mostrar más</a>')
        second = row("22222222-2222-2222-2222-222222222222", "Notice two", "2/2026")
        responses = iter([first, second])
        result = read_board(BOARD, delay_s=0, fetch=lambda request: next(responses), sleep=lambda _: None)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Notice one", "Notice two"])
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
