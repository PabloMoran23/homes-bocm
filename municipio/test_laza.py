"""Deterministic parser and pagination checks for Laza's shared board reader."""
from __future__ import annotations

import unittest
from urllib.parse import urlparse

from municipio.adapters.laza import _article_rows, _planning_inventory, PLANNING_PAGES
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://laza.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, category: str, date: str = "") -> str:
    date_cell = f'<td class="class_dateFrom"><span>{date}</span></td>' if date else ""
    return f'''<tr>
      <td class="class_name"><a href="https://laza.sedelectronica.gal/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode"><span>42/2026</span></td>
      <td class="class_folderName"><span>Procedemento Xenérico</span></td>
      <td class="class_boardCategory"><span>{category}</span></td>
      <td class="class_description"><span>{title} - detalle</span></td>
      {date_cell}
    </tr>'''


def _page(rows: str, more_url: str = "") -> str:
    more = f'''<div class="more_results" id="pager"><button onclick="wicketAjaxGet('{more_url}')">Máis</button></div>''' if more_url else ""
    return f'''<div id="AdvertisementBoardListPanel"><table><tbody>{rows}</tbody></table>{more}</div>'''


class LazaBoardReaderTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_source_metadata(self):
        html = _page(_row("00000000-0000-0000-0000-000000000001", "Axuda para actividades culturais", "Subvencións", "04/06/2026"))
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        row = rows[0]
        self.assertEqual(row["categoria"], "Subvencións")
        self.assertEqual(row["fecha_publicacion"], "2026-06-04")
        self.assertEqual(row["expediente"], "42/2026")
        self.assertEqual(row["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(urlparse(row["url"]).scheme, "https")

    def test_reader_follows_show_more_and_returns_union(self):
        first_url = "https://laza.sedelectronica.gal/?first"
        second_url = "https://laza.sedelectronica.gal/?second"
        first = _page(_row("00000000-0000-0000-0000-000000000002", "Bando de festas", "Avisos", "01/07/2026"), first_url)
        second = _page(_row("00000000-0000-0000-0000-000000000003", "Axuda para actividades culturais", "Subvencións", "04/06/2026"))
        replies = {BOARD: first, first_url: second}
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return replies[request.full_url]

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None, delay_s=0)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Bando de festas", "Axuda para actividades culturais"})

    def test_municipal_archive_parser_keeps_non_urbanism_notice_and_date(self):
        page = '''<section id="content"><table><tbody><tr>
          <td><a href="/index.php/concello-principal/anuncios/231-axuda-cultural">Axuda cultural</a></td>
          <td>28-05-2026</td><td>admin</td>
        </tr></tbody></table></section>'''
        rows = _article_rows(page, "http://www.laza.es/index.php/concello-principal/anuncios")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-05-28")
        self.assertEqual(rows[0]["id"], "laza-web-anuncio-231")

    def test_planning_inventory_has_stable_document_urls(self):
        pages = {
            url: '''<section id="content"><h1>PXOM</h1>
              <a href="http://www.laza.es/images/pxom/01.pdf">01.pdf</a>
              <a href="http://www.laza.es/images/pxom/01.pdf">duplicate link</a>
            </section>'''
            for url in PLANNING_PAGES
        }
        rows = _planning_inventory(pages)
        self.assertEqual(len(rows), 2)
        self.assertEqual(len(rows[0]["documentos"]), 1)
        self.assertTrue(rows[0]["documentos"][0]["url"].startswith("http://"))


if __name__ == "__main__":
    unittest.main()
