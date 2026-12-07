from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://cendeadecizur.sedelectronica.es/board/"


def _row(document_id: str, title: str, procedure: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
<td class="class_folderCode">12/2026</td>
<td class="class_folderName">{procedure}</td>
<td class="class_boardCategory">Anuncios</td>
<td class="class_description">Publicación para información pública</td>
<td class="class_dateFrom">{date}</td>
<a href="/preview-document/{document_id}">Documento</a></tr>'''


class CizurNoticeBoardTests(unittest.TestCase):
    def test_pagination_keeps_non_urbanism_notice(self) -> None:
        first = (
            "<table>"
            + _row("aaaaaaaa-aaaa-4aaa-8aaa-aaaaaaaaaaaa", "Aprobación inicial", "Urbanismo", "01/12/2026")
            + "</table><div id=\"pager\" class=\"more_results\">"
            + "<a onclick=\"wicketAjaxGet('/next')\">Más publicaciones</a></div>"
        )
        second = (
            "<ajax-response>"
            + _row("bbbbbbbb-bbbb-4bbb-8bbb-bbbbbbbbbbbb", "Convocatoria de empleo", "Selección de personal", "02/12/2026")
            + '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
            + "</ajax-response>"
        )
        calls: list[str] = []

        def fetch(request) -> str:
            url = request.full_url
            calls.append(url)
            return first if url == BOARD else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None, delay_s=0)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(row for row in result.anuncios if row["titulo"] == "Convocatoria de empleo")
        self.assertEqual(employment["procedimiento"], "Selección de personal")
        self.assertEqual(employment["categoria"], "Anuncios")
        self.assertEqual(employment["fecha_publicacion"], "2026-12-02")
        self.assertTrue(employment["url"].startswith("https://cendeadecizur.sedelectronica.es/preview-document/"))


if __name__ == "__main__":
    unittest.main()
