from __future__ import annotations

import unittest

from municipio.adapters.sencelles import BANS_URL, parse_archive
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://sencelles.sedelectronica.es/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">{doc_id}</td><td class="class_folderName">General</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicació municipal</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class SencellesAdapterTests(unittest.TestCase):
    def test_archive_includes_non_urbanism_publication_without_date_inference(self):
        html = '''<html><main><h1>Bans i Edictes</h1>
        <p><a href="/wp-content/uploads/2026/12/pressupost.pdf">Aprovació inicial del pressupost</a></p>
        <p><a href="/wp-content/uploads/2026/12/urbanisme.pdf">Edicte urbanístic</a></p></main></html>'''
        rows = parse_archive(html, BANS_URL, "Bans i Edictes")
        self.assertEqual(len(rows), 2)
        budget = next(row for row in rows if "pressupost" in row["titulo"])
        self.assertEqual(budget["categoria"], "Bans i Edictes")
        self.assertNotIn("fecha_publicacion", budget)
        self.assertTrue(budget["url"].startswith("https://www.sencelles.cat/"))

    def test_shared_gestio_reader_follows_multiple_pages(self):
        board_url = "https://sencelles.sedelectronica.es/board/"
        first = (_row("11111111-1111-4111-8111-111111111111", "Pressupost municipal", "Pressupost") +
                 '<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'/next\')">Més</a></div>')
        second_row = _row("22222222-2222-4222-8222-222222222222", "Borsa de personal", "Anuncis")
        second = ('<ajax-response><component id="rows"><![CDATA[' + second_row +
                  ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')

        def fake_fetch(request):
            return first if request.full_url == board_url else second

        result = read_board(board_url, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Borsa de personal")


if __name__ == "__main__":
    unittest.main()
