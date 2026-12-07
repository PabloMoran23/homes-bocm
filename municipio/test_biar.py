import unittest
from unittest.mock import patch

from municipio.adapters.biar import BiarAyuntamientoAdapter, parse_archive_page, read_archive
from municipio.gestiona_board import BoardResult, read_board


class BiarArchiveTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = '''
        <article class="post">
          <h3 class="entry-title"><a href="https://www.biar.es/convocatoria-ayudas/">Convocatoria de ayudas deportivas</a></h3>
          <time datetime="2026-12-03T10:00:00+01:00">03/12/2026</time>
          <div class="td-excerpt">Propuesta provisional de ayudas a entidades deportivas.</div>
        </article>
        <div class="page-nav"><span class="pages">Page 1 of 1</span></div>
        '''
        rows, next_url = parse_archive_page(page, "https://www.biar.es/category/ajuntament/")
        self.assertIsNone(next_url)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de ayudas deportivas")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")

    def test_follows_all_archive_pages_and_marks_failed_page_truncated(self):
        pages = {
            "https://www.biar.es/category/ajuntament/": '''<article><h2 class="entry-title"><a href="https://www.biar.es/notice-one/">Pleno ordinario</a></h2></article><a aria-label="next-page" href="/category/ajuntament/page/2/">Next</a>''',
            "https://www.biar.es/category/ajuntament/page/2/": '''<article><h2 class="entry-title"><a href="https://www.biar.es/notice-two/">Anuncio de exposición pública</a></h2></article>''',
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        result = read_archive(fetch=fetch)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(len(visited), 2)
        self.assertFalse(result.truncated)

        def fail_second(url):
            if url.endswith("/page/2/"):
                raise OSError("temporary failure")
            return pages[url]

        failed = read_archive(fetch=fail_second)
        self.assertEqual(len(failed.anuncios), 1)
        self.assertTrue(failed.truncated)


class BiarGestionaReaderTests(unittest.TestCase):
    @staticmethod
    def _row(document_id, title, category):
        return f'''<tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td><td class="class_folderCode">22/2026</td><td class="class_folderName">Procedimiento genérico</td><td class="class_boardCategory">{category}</td><td class="class_description">Publicación municipal</td><td class="class_dateFrom">07/12/2026</td></tr>'''

    def test_shared_reader_keeps_non_urbanism_rows_and_paginates(self):
        first = self._row("00000000-0000-0000-0000-000000000001", "Convocatoria ayudas", "Subvenciones")
        second = self._row("00000000-0000-0000-0000-000000000002", "Aviso de exposición pública", "Anuncios")
        page1 = f'<table>{first}</table><a class="more_results" wicketAjaxGet("/board?ajax=1")>Más</a>'
        page2 = f'<table>{second}</table>'

        def fetch(request):
            return page1 if request.full_url.endswith("/board/") else page2

        result = read_board("https://biar.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["categoria"], "Subvenciones")
        self.assertEqual(result.anuncios[1]["titulo"], "Aviso de exposición pública")
        self.assertFalse(result.truncated)


if __name__ == "__main__":
    unittest.main()
