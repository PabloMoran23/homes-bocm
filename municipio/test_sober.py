from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://concellodesober.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedemento Xenérico</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Documento oficial</td>
      <td class="class_dateFrom">06/12/2026</td>
    </tr>'''


def _page(row: str, more: bool = False) -> str:
    control = '''<a class="more_results" onclick="wicketAjaxGet('/next',null)">Mostrar más</a>''' if more else ""
    return f'<div id="AdvertisementBoardListPanel"><table>{row}</table>{control}</div>'


class SoberBoardTests(unittest.TestCase):
    def test_reads_all_rows_including_non_urbanism_and_paginates(self):
        first = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Empleo"), more=True)
        second = _page(_row("00000000-0000-0000-0000-000000000002", "Bando de tráfico", "Anuncios"))
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(
            "https://concellodesober.sedelectronica.gal/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Convocatoria de empleo", "Bando de tráfico"])
        self.assertEqual(result.anuncios[0]["categoria"], "Empleo")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://"))

    def test_deduplicates_repeated_rows_across_pages(self):
        row = _row("00000000-0000-0000-0000-000000000003", "Acta plenaria")
        first, second = _page(row, more=True), _page(row)
        count = 0

        def fetch(request: Request) -> str:
            nonlocal count
            count += 1
            return first if count == 1 else second

        result = read_board("https://concellodesober.sedelectronica.gal/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
