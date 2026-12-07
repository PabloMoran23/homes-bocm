from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.calera_y_chozas import parse_planning_inventory, read_avisos_archive


BOARD_URL = "https://caleraychozas.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://caleraychozas.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">Aviso municipal</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


class CaleraYChozasAdapterTests(unittest.TestCase):
    def test_planning_inventory_keeps_official_pdf_links(self):
        page = '''<html><a href="/urbanismo/pdf/nnss.pdf">Normas Subsidiarias</a>
          <a href="https://example.org/outside.pdf">Fuera</a></html>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://caleraychozas.com/urbanismo/pdf/nnss.pdf")
        self.assertEqual(rows[0]["titulo"], "Normas Subsidiarias")

    def test_non_urbanism_notice_is_preserved(self):
        page = _row("b4625119-b11d-417d-9f74-9930da4242d6", "Lista definitiva de candidatos a jurado 25/26", "16/01/2025")
        rows = parse_rows(page, BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Lista definitiva de candidatos a jurado 25/26")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-01-16")
        self.assertEqual(rows[0]["categoria"], "Anuncios")

    def test_shared_reader_follows_additional_pages(self):
        first = f'''<html><table>{_row("11111111-1111-1111-1111-111111111111", "Anuncio inicial", "01/02/2025")}</table>
          <a class="more_results" href="#" onclick="wicketAjaxGet('../?page=2',null)">Mostrar más</a></html>'''
        second = f'''<ajax-response><component id="table"><![CDATA[<table>{_row("22222222-2222-2222-2222-222222222222", "Bando de fiestas", "02/02/2025")}</table>]]></component></ajax-response>'''
        calls = []

        def fake_fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD_URL, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Anuncio inicial", "Bando de fiestas"])

    def test_official_avisos_archive_follows_pagination(self):
        base = "https://caleraychozas.com/actualidad/avisos-calera-y-chozas/"
        page1 = '''<article class="post_archive"><div class="entry-meta"><span class="entry-date">5 enero 2025</span></div>
          <h3 class="entry-title"><a href="https://caleraychozas.com/aviso-uno">Aviso uno</a></h3>
          <div class="entry-content">Descripción uno</div></article>
          <a rel="next" href="/actualidad/avisos-calera-y-chozas/page/2/">Next</a>'''
        page2 = '''<article class="post_archive"><div class="entry-meta"><span class="entry-date">6 enero 2025</span></div>
          <h3 class="entry-title"><a href="https://caleraychozas.com/aviso-dos">Aviso dos</a></h3>
          <div class="entry-content">Descripción dos</div></article>'''
        content = {
            base: (base, page1),
            base + "page/2/": (base + "page/2/", page2),
            "https://caleraychozas.com/aviso-uno": ("https://caleraychozas.com/aviso-uno", "<div class='entry-content'>Detalle uno</div>"),
            "https://caleraychozas.com/aviso-dos": ("https://caleraychozas.com/aviso-dos", "<div class='entry-content'>Detalle dos</div>"),
        }
        calls = []

        def fake_fetch(url):
            calls.append(url)
            return content[url]

        rows, clicks, truncated = read_avisos_archive(
            base_url=base, fetch=fake_fetch, delay_s=0,
        )
        self.assertEqual(len(rows), 2)
        self.assertEqual(clicks, 1)
        self.assertFalse(truncated)
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-01-05")
        self.assertEqual(len(calls), 4)


if __name__ == "__main__":
    unittest.main()
