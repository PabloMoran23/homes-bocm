import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board

BOARD = "https://sierraengarceran.sedelectronica.es/board/"


def row(doc, title, category="Anuncis", date="03/12/2026"):
    return f'''<tr><td class="class_name">{title}</td><td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td><td class="class_boardCategory">{category}</td><td class="class_dateFrom">{date}</td><td><a href="/preview-document/{doc}">document</a></td></tr>'''


class SierraEngarceranBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_metadata_and_iso_date(self):
        parsed = parse_rows(row("11111111-1111-1111-1111-111111111111", "Bando elección Juez de Paz", "Edictes"), BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Bando elección Juez de Paz")
        self.assertEqual(parsed[0]["categoria"], "Edictes")
        self.assertEqual(parsed[0]["expediente"], "EXP-1")
        self.assertEqual(parsed[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(parsed[0]["url"], "https://sierraengarceran.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")

    def test_reader_follows_show_more_and_deduplicates(self):
        first = row("11111111-1111-1111-1111-111111111111", "Bando municipal") + '''<div id="pager" class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</div>'''
        second = row("22222222-2222-2222-2222-222222222222", "Oferta empleo") + '''<div id="pager" style="display:none"></div>'''
        seen = []
        def fetch(request: Request) -> str:
            seen.append(request.full_url)
            return first if len(seen) == 1 else second
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(seen, [BOARD, "https://sierraengarceran.sedelectronica.es/next"])

    def test_duplicate_rows_keep_one_stable_record(self):
        duplicate_page = row("11111111-1111-1111-1111-111111111111", "Bando municipal")
        first = duplicate_page + '''<div id="pager" class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</div>'''
        result = read_board(BOARD, fetch=lambda req: first if req.full_url == BOARD else '<ajax-response><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>',
                            sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
