import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id: str, title: str, date: str) -> str:
    return (
        '<tr><td class="class_name"><a href="https://cardenadijo.sedelectronica.es/'
        f'preview-document/{doc_id}" title="{title}">{title}</a></td>'
        '<td class="class_folderCode">EXP/1</td>'
        '<td class="class_folderName">Procedimiento abierto</td>'
        '<td class="class_boardCategory">Empleo</td>'
        '<td class="class_description">Descripción</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


def page(rows: str, more: bool = False) -> str:
    pager = (
        '<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'../?next=1\')">Más</a></div>'
        if more else ""
    )
    return '<div id="AdvertisementBoardListPanel"><table><tbody>' + rows + '</tbody></table>' + pager + '</div>'


class CardenadijoBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        parsed = parse_rows(page(row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "06/12/2026")), "https://cardenadijo.sedelectronica.es/board/")
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(parsed[0]["categoria"], "Empleo")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-06")

    def test_reader_visits_next_page_and_unions_rows(self):
        first = page(row("11111111-1111-4111-8111-111111111111", "Bando", "01/12/2026"), more=True)
        second = page(row("22222222-2222-4222-8222-222222222222", "Subvención", "02/12/2026"))
        seen = []

        def fetch(request):
            seen.append(request.full_url)
            return first if len(seen) == 1 else second

        result = read_board("https://cardenadijo.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({item["titulo"] for item in result.anuncios}, {"Bando", "Subvención"})


if __name__ == "__main__":
    unittest.main()
