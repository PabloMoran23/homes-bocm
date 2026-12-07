import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://puentedegenave.sedelectronica.es/board/"


def row(doc_id, title, description, date):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Otros</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">{description}</td>
<td class="class_dateFrom">{date}</td></tr>'''


class PuenteDeGenaveBoardTests(unittest.TestCase):
    def test_includes_non_urbanism_notice_and_source_metadata(self):
        html = row("11111111-1111-1111-1111-111111111111", "Censo electoral", "Número de electores", "09/11/2026")
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "Censo electoral")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["procedimiento"], "Otros")
        self.assertEqual(record["fecha_publicacion"], "2026-11-09")
        self.assertEqual(record["url"], "https://puentedegenave.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reads_all_pages(self):
        first = '<table class="AdvertisementBoardListPanel">' + row(
            "11111111-1111-1111-1111-111111111111", "Aviso", "General", "09/11/2026"
        ) + '</table><a class="more_results" href="#" onclick="wicketAjaxGet(\'../?page=2\')">Más</a>'
        second = '<table class="AdvertisementBoardListPanel">' + row(
            "22222222-2222-2222-2222-222222222222", "Bolsa de empleo", "Selección", "10/11/2026"
        ) + '</table>'
        responses = iter((first, second))
        result = read_board(BOARD, fetch=lambda request: next(responses), delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
