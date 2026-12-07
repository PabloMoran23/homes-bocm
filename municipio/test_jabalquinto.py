import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://jabalquinto.sedelectronica.es/board/"


def row(title, category="Anuncios"):
    return f'''<tr><td class="class_name"><span>{title}</span></td>
    <td class="class_folderCode"><span>EXP-1</span></td>
    <td class="class_folderName"><span>Procedimiento municipal</span></td>
    <td class="class_boardCategory"><span>{category}</span></td>
    <td class="class_description"><span>Descripción</span></td>
    <td class="class_dateFrom"><span>02/07/2026</span></td></tr>'''


class JabalquintoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        records = parse_rows(row("Convocatoria de empleo", "Recursos Humanos"), BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(records[0]["categoria"], "Recursos Humanos")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-07-02")
        self.assertEqual(records[0]["expediente"], "EXP-1")

    def test_reader_visits_second_page(self):
        first = '<table class="AdvertisementBoardListPanel">' + row("Aviso página uno") + '</table>' + '''
        <div class="more_results" id="pager"><button onclick="wicketAjaxGet('../?page=2',null)">Más</button></div>'''
        second = '<table>' + row("Aviso página dos", "Normativa") + '</table>'
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Aviso página uno", "Aviso página dos"])
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
