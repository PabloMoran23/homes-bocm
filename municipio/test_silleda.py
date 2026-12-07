import html
import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.silleda import parse_employment_archive, parse_pxom_inventory


def _row(document_id: str, title: str) -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{document_id}" title="{title}">{title}</a>'
        '</td><td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento municipal</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">03/12/2026</td></tr>'
    )


class SilledaAdapterTests(unittest.TestCase):
    def test_archive_captures_non_urbanism_notice_and_explicit_date(self):
        page = '''<div><a href="/wp/wp-content/uploads/2019/03/Boletin-de-Ofertas-de-Emprego-11-03-2019.pdf">Boletín de Ofertas de Emprego 11-03-2019</a>
        <a href="/wp/wp-content/uploads/2019/03/Boletin-de-Ofertas-de-Emprego-11-03-2019.pdf">_Silleda</a></div>'''
        rows = parse_employment_archive(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2019-03-11")
        self.assertEqual(rows[0]["categoria"], "Boletín municipal de ofertas de emprego")
        self.assertIn("silleda.es/wp/wp-content/uploads", rows[0]["url"])

    def test_empty_archive_is_not_mistaken_for_a_complete_empty_source(self):
        with self.assertRaises(ValueError):
            parse_employment_archive("<html><body>No visible records</body></html>")

    def test_pxom_inventory_preserves_official_attachments_without_invented_date(self):
        rows = parse_pxom_inventory(
            '<article class="post_item_single"><section class="post_content">'
            '<a href="https://silleda.es/?wpdmdl=123">PXOM memoria</a>'
            '</section></article>'
        )
        self.assertEqual(len(rows), 1)
        self.assertNotIn("fecha", rows[0])
        self.assertEqual(rows[0]["documentos"][0]["url"], "https://silleda.es/?wpdmdl=123")

    def test_shared_gestiona_reader_visits_second_page_and_keeps_nonurban_notice(self):
        first = (
            '<table>' + _row("11111111-1111-4111-8111-111111111111", "Resolución de padrón") + '</table>'
            '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'?page=2\')">Más</a>'
        )
        second_row = _row("22222222-2222-4222-8222-222222222222", "Aprobación definitiva ordenanza")
        xml = (
            '<ajax-response><component id="pager">'
            '&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;'
            '</component><component id="rows">'
            + html.escape('<table>' + second_row + '</table>')
            + '</component></ajax-response>'
        )
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else xml

        result = read_board("https://silleda.sedelectronica.gal/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["titulo"], "Resolución de padrón")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprobación definitiva ordenanza")
        self.assertTrue(all(row["id"].startswith("gestiona-") for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
