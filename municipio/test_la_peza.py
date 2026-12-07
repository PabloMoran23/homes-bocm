from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, description: str, published: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://lapeza.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">12/2026</td><td class="class_folderName">Padrón Municipal</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">{description}</td>
<td class="class_dateFrom">{published}</td></tr>'''


class LaPezaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        first = _row("11111111-1111-4111-8111-111111111111", "Lista de candidatos a jurado", "Lista bienal", "26/10/2026")
        page = f'''<table><tbody>{first}</tbody></table>'''
        from municipio.gestiona_board import parse_rows
        rows = parse_rows(page, "https://lapeza.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Lista de candidatos a jurado")
        self.assertEqual(rows[0]["procedimiento"], "Padrón Municipal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-26")

    def test_reader_follows_additional_board_page(self):
        one = _row("11111111-1111-4111-8111-111111111111", "Notice 1", "Description 1", "01/10/2026")
        two = _row("22222222-2222-4222-8222-222222222222", "Notice 2", "Description 2", "02/10/2026")
        first = f'''<table><tbody>{one}</tbody></table><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">More</a>'''
        second = f'''<table><tbody>{one}{two}</tbody></table>'''
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return first if len(requests) == 1 else second

        result = read_board("https://lapeza.sedelectronica.es/board/", fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Notice 1", "Notice 2"])


if __name__ == "__main__":
    unittest.main()
