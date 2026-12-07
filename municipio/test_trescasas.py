"""Deterministic tests for Trescasas notice and planning parsers."""
import unittest

from municipio.adapters.trescasas import parse_planning_inventory
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aytotrescasas.sedelectronica.es/board/"


def notice_row(doc_id: str, title: str, procedure: str = "Disposiciones Normativas") -> str:
    return f'''<table><tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderName">{procedure}</td><td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Publicación municipal</td><td class="class_dateFrom">03/11/2026</td></tr></table>'''


class TrescasasAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        html = notice_row("bcfb35e4-d286-408e-b56f-79ecb423f779", "Anuncio padrón fiscal")
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio padrón fiscal")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-03")
        self.assertEqual(rows[0]["procedimiento"], "Disposiciones Normativas")

    def test_shared_reader_follows_multiple_pages(self):
        first = notice_row("bcfb35e4-d286-408e-b56f-79ecb423f779", "Anuncio padrón fiscal") + '''
        <div id="pager"><a class="more_results" href="#" onclick="wicketAjaxGet('/next')">Mostrar más</a></div>'''
        second = notice_row("6d1a9473-4f48-4f73-b74e-ef7e0bbd8e13", "Convocatoria de empleo público")
        requests_seen = []

        def fake_fetch(request):
            requests_seen.append(request.full_url)
            return first if len(requests_seen) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Convocatoria de empleo público")

    def test_planning_inventory_uses_stable_absolute_document_urls(self):
        document = '''<main id="genesis-content"><a href="/wp-content/uploads/2018/11/TOMO-5_DN-NU_2016.pdf">Descargar</a>
        <a href="https://example.org/other.pdf">fuera de fuente</a></main>'''
        rows = parse_planning_inventory(document)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["url"], "https://www.aytotrescasas.es/wp-content/uploads/2018/11/TOMO-5_DN-NU_2016.pdf")
        self.assertEqual(rows[0]["tipo"], "planeamiento_urbanistico")
        self.assertNotIn("fecha", rows[0])


if __name__ == "__main__":
    unittest.main()
