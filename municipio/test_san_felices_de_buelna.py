from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://sanfelicesdebuelna.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str, category: str, procedure: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1/2026</td><td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Publicación oficial</td>
<td class="class_dateFrom">{date}</td></tr>'''


class SanFelicesDeBuelnaBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_metadata(self):
        document_id = "12345678-1234-1234-1234-123456789abc"
        html = row(document_id, "Lista provisional de empleo", "02/12/2026", "Anuncios", "Empleo")

        notices = parse_rows(html, BOARD)

        self.assertEqual(len(notices), 1)
        notice = notices[0]
        self.assertEqual(notice["titulo"], "Lista provisional de empleo")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["procedimiento"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-02")
        self.assertEqual(notice["expediente"], "EXP-1/2026")
        self.assertEqual(notice["url"], f"https://sanfelicesdebuelna.sedelectronica.es/preview-document/{document_id}")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_reads_all_pages_until_gestiona_has_no_more_link(self):
        id1 = "aaaaaaaa-1111-1111-1111-111111111111"
        id2 = "bbbbbbbb-2222-2222-2222-222222222222"
        first = (
            '<table><tbody>' + row(id1, "Bando municipal", "01/12/2026", "Bandos", "Bandos")
            + '</tbody></table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/board?cursor=next\')">Mostrar más</a>'
        )
        second_fragment = '<table><tbody>' + row(id2, "Acuerdo de pleno", "30/11/2026", "Anuncios", "Órganos colegiados") + '</tbody></table>'
        second = '<ajax-response><component id="items"><![CDATA[' + second_fragment + ']]></component></ajax-response>'
        responses = iter((first, second))
        requests = []

        def fetch(request):
            requests.append(request)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {id1, id2})


if __name__ == "__main__":
    unittest.main()
