import unittest

from municipio.adapters.la_fuliola import LaFuliolaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def archive_page(title, slug, next_href=""):
    following = f'<a href="{next_href}">11 elements següents</a>' if next_href else ""
    return f'''<html><body><article class="entry"><div class="summary">
      <a href="https://www.fuliola.cat/actualitat/avisos-pregons/{slug}">{title}</a>
      </div></article>{following}</body></html>'''


def detail(title, date_text=""):
    time = f'<time datetime="{date_text}">{date_text}</time>' if date_text else ""
    return f'''<html><body><article class="entry"><h1>{title}</h1>
      <div class="entry-content"><p>Municipal information.</p>{time}</div>
      </article></body></html>'''


def board_row(doc_id, title, category):
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td><td class="class_folderName">General</td>
      <td class="class_boardCategory">{category}</td><td class="class_description">Public notice</td>
      <td class="class_dateFrom">05/12/2026</td></tr>'''


class LaFuliolaAdapterTests(unittest.TestCase):
    def test_archive_pagination_includes_non_urbanism_notices(self):
        first_url = "https://www.fuliola.cat/actualitat/avisos-pregons"
        second_url = first_url + "?b_start:int=20"
        pages = {
            first_url: archive_page("Canvi d'horari del consultori", "horari", second_url),
            second_url: archive_page("Avis de padró fiscal", "padro"),
            "https://www.fuliola.cat/actualitat/avisos-pregons/horari": detail("Canvi d'horari del consultori"),
            "https://www.fuliola.cat/actualitat/avisos-pregons/padro": detail("Avis de padró fiscal", "2026-12-01T10:00:00"),
        }
        adapter = LaFuliolaAyuntamientoAdapter("la-fuliola")
        rows, pages_seen, truncated = adapter._read_archive(first_url, pages.__getitem__)
        self.assertEqual(pages_seen, 2)
        self.assertFalse(truncated)
        self.assertEqual(len(rows), 2)
        by_title = {row["titulo"]: row for row in rows}
        self.assertIn("Canvi d'horari del consultori", by_title)
        self.assertIsNone(by_title["Canvi d'horari del consultori"].get("fecha_publicacion"))
        self.assertEqual(by_title["Avis de padró fiscal"]["fecha_publicacion"], "2026-12-01")

    def test_shared_gestiona_reader_paginates_without_topic_filter(self):
        board_url = "https://lafuliola.eadministracio.cat/board/"
        first = f'''<table>{board_row('11111111-1111-4111-8111-111111111111', 'Canvi horari servei', 'General')}</table>
          <a id="pager" class="more_results" onclick="wicketAjaxGet('/next')">More</a>'''
        second_row = board_row('22222222-2222-4222-8222-222222222222', 'Pla urbanístic', 'Urbanisme')
        second = ('<ajax-response>'
                  '<component id="rows"><![CDATA[' + second_row + ']]></component>'
                  '<component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component>'
                  '</ajax-response>')
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(board_url, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row.get("categoria") for row in result.anuncios}, {"General", "Urbanisme"})


if __name__ == "__main__":
    unittest.main()
