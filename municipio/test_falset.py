import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://falset.eadministracio.cat/board/"


def row(doc_id, title, category):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procediment</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Detall</td></tr>'''


class FalsetBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = row("11111111-1111-1111-1111-111111111111", "Convocatòria de personal", "Ocupació")
        from municipio.gestiona_board import parse_rows
        records = parse_rows(html, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatòria de personal")
        self.assertEqual(records[0]["categoria"], "Ocupació")
        self.assertEqual(records[0]["url"], "https://falset.eadministracio.cat/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reader_follows_a_second_page(self):
        first = (row("11111111-1111-1111-1111-111111111111", "Convocatòria", "Anuncis") +
                 '''<div id="pager"><a id="moreLink" class="more_results" onclick="wicketAjaxGet('/next')">Més</a></div>''')
        second = row("22222222-2222-2222-2222-222222222222", "Ordenança", "Normativa")
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Convocatòria", "Ordenança"})


if __name__ == "__main__":
    unittest.main()
