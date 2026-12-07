import unittest
import urllib.request

from municipio.adapters.trijueque import ARCHIVE_URL, parse_archive_page, read_archive
from municipio.gestiona_board import parse_rows, read_board


def _row(document_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{document_id}/2026</td>
    <td class="class_folderName">Procedimiento genérico</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción del aviso</td>
    <td class="class_dateFrom">06/12/2026</td>
    <td><a href="/preview-document/{document_id}">Documento</a></td></tr>'''


class TrijuequeAdapterTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo público", "Empleo")
        rows = parse_rows(page, "https://trijueque.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-06")
        self.assertTrue(rows[0]["url"].startswith("https://trijueque.sedelectronica.es/preview-document/"))

    def test_shared_gestiona_reader_paginates_all_notices(self):
        first = _row("11111111-1111-4111-8111-111111111111", "Oferta de empleo") + '''
        <a id="pager" class="more_results" onclick="wicketAjaxGet('/next')">Mostrar más</a>'''
        second = _row("22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "Normativa")
        hidden = '<div id="pager" style="display:none"></div>'
        response = ('<ajax-response><component id="rows"><![CDATA[' + second +
                    ']]></component><component id="pager"><![CDATA[' + hidden +
                    ']]></component></ajax-response>')
        calls = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else response

        result = read_board("https://trijueque.sedelectronica.es/board/", fetch=fetch, delay_s=0)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Normativa")

    def test_municipal_archive_pagination_and_article_details(self):
        second_url = "https://trijueque.es/index.php?id=10&view=category&limitstart=3"
        first_page = '''<a href="/index.php?view=article&id=101:presupuesto&catid=10">Presupuesto</a>
            <div class="pagination"><a href="?id=10&amp;view=category&amp;limitstart=3">Siguiente</a></div>'''
        second_page = '<a href="/index.php?view=article&id=102:empleo&catid=10">Nombramiento auxiliar administrativo</a>'
        article_101 = '''<h1>Aprobación definitiva del presupuesto</h1>
            <time itemprop="dateCreated" datetime="2024-12-02T17:12:15+00:00">02.Dic.2024</time>
            <article>Publicación de las cuentas municipales</article>
            <a href="/images/tablon/presupuesto.pdf">Publicación BOP</a>'''
        article_102 = '<h1>Nombramiento auxiliar administrativo</h1>'
        pages = {
            ARCHIVE_URL: first_page,
            second_url: second_page,
            "https://trijueque.es/index.php?view=article&id=101:presupuesto&catid=10": article_101,
            "https://trijueque.es/index.php?view=article&id=102:empleo&catid=10": article_102,
        }

        def fetch(request: urllib.request.Request) -> str:
            return pages[request.full_url]

        rows, page_count, truncated, visited = read_archive(fetch=fetch)
        self.assertEqual(page_count, 2)
        self.assertEqual(len(rows), 2)
        self.assertFalse(truncated)
        self.assertIn(second_url, visited)
        first = next(row for row in rows if row["documento_id"] == "101")
        self.assertEqual(first["fecha_publicacion"], "2024-12-02")
        self.assertEqual(first["adjuntos"][0]["url"], "https://trijueque.es/images/tablon/presupuesto.pdf")

    def test_archive_page_ignores_external_links(self):
        records, pages = parse_archive_page(
            '<a href="https://example.org/index.php?view=article&id=1&catid=10">Fake</a>',
            ARCHIVE_URL,
        )
        self.assertEqual(records, [])
        self.assertEqual(pages, [])


if __name__ == "__main__":
    unittest.main()
