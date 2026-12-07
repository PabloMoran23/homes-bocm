from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://cabradelsantocristo.sedelectronica.es/board/"


def row(doc_id: str, title: str, date: str = "03/12/2026") -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
<td class="class_folderCode">1300/2026</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">Anuncios</td><td class="class_description">Publicación municipal</td>
<td class="class_dateFrom">{date}</td></tr>'''


class CabraDelSantoCristoBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_source_metadata(self) -> None:
        records = parse_rows(row("ba7b27f9-0b28-4fc3-9049-482a9d4cb93e", "APERTURA PLAZO SOLICITUD SERVICIO GUARDERIA TEMPORERA"), BOARD)
        self.assertEqual(len(records), 1)
        record = records[0]
        self.assertEqual(record["titulo"], "APERTURA PLAZO SOLICITUD SERVICIO GUARDERIA TEMPORERA")
        self.assertEqual(record["categoria"], "Anuncios")
        self.assertEqual(record["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(record["fecha_publicacion"], "2026-12-03")
        self.assertEqual(record["url"], "https://cabradelsantocristo.sedelectronica.es/preview-document/ba7b27f9-0b28-4fc3-9049-482a9d4cb93e")

    def test_reads_all_pages_and_deduplicates(self) -> None:
        first = row("ba7b27f9-0b28-4fc3-9049-482a9d4cb93e", "APERTURA PLAZO SOLICITUD SERVICIO GUARDERIA TEMPORERA")
        second = row("b7c5f2da-fab9-40a4-8b36-ceb99e91b1a7", "TRASLADO ELECTORES", "25/11/2026")
        page1 = first + '''<a id="pager" class="more_results" onclick="wicketAjaxGet('/ajax?page=2')">Mostrar más</a>'''
        page2 = ("<ajax-response><component id=\"pager\">&lt;div id=\"pager\" style=\"display:none\"&gt;&lt;/div&gt;</component>"
                 f"<component id=\"rows\">{second.replace('<', '&lt;').replace('>', '&gt;')}</component></ajax-response>")
        seen: list[str] = []

        def fake_fetch(request: Request) -> str:
            seen.append(request.full_url)
            return page1 if len(seen) == 1 else page2

        result = read_board(BOARD, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("/ajax?page=2", seen[1])
        self.assertEqual([x["fecha_publicacion"] for x in result.anuncios], ["2026-12-03", "2026-11-25"])


if __name__ == "__main__":
    unittest.main()
