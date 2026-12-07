from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


def row(doc_id: str, title: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-{doc_id[:4]}</td>
    <td class="class_boardCategory">General</td>
    <td><a href="/preview-document/{doc_id}">Ver</a></td></tr>'''


class PinaDeEbroBoardTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_and_absolute_document_link(self):
        doc_id = "12345678-1234-1234-1234-123456789012"
        records = parse_rows(row(doc_id, "Convocatoria de empleo público"),
                             "https://pinaebro.sedelectronica.es/board/")
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(records[0]["expediente"], "EXP-1234")
        self.assertEqual(records[0]["url"], f"https://pinaebro.sedelectronica.es/preview-document/{doc_id}")

    def test_reads_all_pages_and_deduplicates(self):
        id1 = "12345678-1234-1234-1234-123456789012"
        id2 = "22345678-1234-1234-1234-123456789012"
        first = ("<table>" + row(id1, "Aviso municipal") + "</table>"
                 "<a class=\"more_results\" href=\"/next\" onclick=\"wicketAjaxGet('/next')\">Más</a>")
        second = "<ajax-response>" + row(id1, "Aviso municipal") + row(id2, "Bases de ayuda") + "</ajax-response>"
        fetched = []

        def fetch(request):
            fetched.append(request.full_url)
            return first if len(fetched) == 1 else second

        result = read_board("https://pinaebro.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(fetched), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
