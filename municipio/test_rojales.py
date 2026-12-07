"""Deterministic tests for Rojales notice capture configuration and parsing."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento público</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="https://rojales.sedelectronica.es/preview-document/{doc_id}">PDF</a></td></tr>'''


class RojalesNoticeTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        document = "6a1630f6-6b2b-41b1-9687-ec52a3ddd288"
        rows = parse_rows(_row(document, "Concesión de subvención", "Ayudas y Subvenciones", "03/12/2026"),
                          "https://rojales.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Concesión de subvención")
        self.assertEqual(rows[0]["categoria"], "Ayudas y Subvenciones")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(rows[0]["url"], f"https://rojales.sedelectronica.es/preview-document/{document}")
        again = parse_rows(_row(document, "Concesión de subvención", "Ayudas y Subvenciones", "03/12/2026"),
                           "https://rojales.sedelectronica.es/board/")
        self.assertEqual(rows[0]["id"], again[0]["id"])
        self.assertRegex(rows[0]["id"], r"^gestiona-[0-9a-f]{20}$")

    def test_shared_reader_collects_all_rows_across_pages(self):
        first_id = "6a1630f6-6b2b-41b1-9687-ec52a3ddd288"
        second_id = "8db1f434-7832-485c-bf9c-3f8dee8d9f02"
        first = (_row(first_id, "Acta de selección", "Empleo Público", "04/12/2026") +
                 """<a class="more_results" href="#" onclick="wicketAjaxGet('/more-1',null,null)">Mostrar más</a>""")
        second = _row(second_id, "Concesión de subvención", "Ayudas y Subvenciones", "03/12/2026")
        requests = []

        def fake_fetch(request):
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board("https://rojales.sedelectronica.es/board/", max_clicks=3,
                            delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Empleo Público", "Ayudas y Subvenciones"})


if __name__ == "__main__":
    unittest.main()
