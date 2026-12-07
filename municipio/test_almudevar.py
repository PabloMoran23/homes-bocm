import unittest

from municipio.adapters.almudevar import crawl_municipal_board, crawl_subsidy_board, deduplicate_union, parse_municipal_page, parse_subsidy_page


def _article(asset_id: str, title: str, date: str, description: str) -> str:
    return f'''<div class="journal-content-article" data-analytics-asset-id="{asset_id}">
      <div class="template template-news bando detail">
        <div class="portlet-title h3">{title}</div>
        <span class="date">{date}</span>
        <div class="description"><p>{description}</p>
          <a href="/documents/{asset_id}/aviso.pdf">Documento</a></div>
        <div class="documents-wrapper"><ul class="files"><li><a href="/documents/{asset_id}/aviso.pdf">PDF oficial</a></li></ul></div>
      </div></div>'''


class AlmudevarNoticeParserTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_date_and_attachment(self):
        source = _article("55", "Aviso de cierre temporal del consultorio", "07-03-2026", "El consultorio permanecerá cerrado el lunes.")
        rows = parse_municipal_page(source, "https://www.xn--almudvar-f1a.es/tabl%C3%B3n-de-anuncios")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso de cierre temporal del consultorio")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-07")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.xn--almudvar-f1a.es/documents/55/aviso.pdf")
        self.assertTrue(rows[0]["id"].startswith("almudevar-web-"))

    def test_crawler_visits_all_exposed_pages_and_deduplicates(self):
        first_url = "https://www.xn--almudvar-f1a.es/tabl%C3%B3n-de-anuncios"
        second_url = first_url + "?page=2"
        pages = {
            first_url: _article("1", "Aviso vecinal", "01-01-2026", "Primera página.") + f'<div class="lfr-pagination-buttons"><a href="{second_url}">Siguiente</a></div>',
            second_url: _article("2", "Bando de fiestas", "02-01-2026", "Segunda página.") + '<div class="lfr-pagination-buttons"><li class="disabled"><a href="javascript:;">Siguiente</a></li></div>',
        }
        visited = []

        def fetch(url):
            visited.append(url)
            return pages[url]

        rows, page_count, truncated = crawl_municipal_board(first_url, fetch=fetch)
        self.assertEqual(visited, [first_url, second_url])
        self.assertEqual(page_count, 2)
        self.assertFalse(truncated)
        self.assertEqual([row["titulo"] for row in rows], ["Aviso vecinal", "Bando de fiestas"])

    def test_union_merges_shared_official_document(self):
        document_id = "12345678-1234-1234-1234-123456789abc"
        managed = {"id": "gestiona-stable", "fuente": "gestiona", "documento_id": document_id,
                   "url": f"https://almudevar.sedelectronica.es/preview-document/{document_id}", "titulo": "BOPHU"}
        municipal = {"id": "almudevar-web-stable", "fuente": "web_municipal_almudevar",
                     "titulo": "Resolución completa del Ayuntamiento", "fecha_publicacion": "2026-01-02",
                     "adjuntos": [{"titulo": "Resolución", "url": f"https://almudevar.sedelectronica.es/preview-document/{document_id}"}]}
        rows = deduplicate_union([[managed], [municipal]])
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "gestiona-stable")
        self.assertEqual(rows[0]["titulo"], "Resolución completa del Ayuntamiento")
        self.assertEqual(set(rows[0]["fuente_original"]), {"gestiona", "web_municipal_almudevar"})
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-01-02")

    def test_union_keeps_distinct_entries_from_one_board(self):
        document_id = "12345678-1234-1234-1234-123456789abc"
        first = {"id": "web-one", "fuente": "web_municipal_almudevar", "titulo": "Aviso uno",
                 "adjuntos": [{"url": f"https://site.test/{document_id}"}]}
        second = {"id": "web-two", "fuente": "web_municipal_almudevar", "titulo": "Aviso dos",
                  "adjuntos": [{"url": f"https://site.test/{document_id}"}]}
        rows = deduplicate_union([[first, second]])
        self.assertEqual(len(rows), 2)

    def test_failed_later_page_keeps_rows_and_marks_truncated(self):
        first_url = "https://www.xn--almudvar-f1a.es/tabl%C3%B3n-de-anuncios"
        second_url = first_url + "?page=2"
        first = _article("1", "Aviso vecinal", "01-01-2026", "Primera página.") + f'<div class="lfr-pagination-buttons"><a href="{second_url}">Siguiente</a></div>'

        def fetch(url):
            if url == first_url:
                return first
            raise OSError("temporary page failure")

        rows, pages, truncated = crawl_municipal_board(first_url, fetch=fetch)
        self.assertEqual(len(rows), 1)
        self.assertEqual(pages, 1)
        self.assertTrue(truncated)

    def test_subsidy_archive_preserves_documented_date_category_and_detail_files(self):
        listing = '''<div class="template-abstract-cards"><div class="card">
          <span class="date">jueves, 1 octubre 2026</span>
          <a class="card-title" href="https://www.xn--almudvar-f1a.es/ayudas-y-subvenciones/-/asset_publisher/X/content/id/77">Ayuda municipal</a>
          <span class="categories"><span class="category">Convocatoria de subvenciones</span></span>
          <p class="card-text">Descripción breve.</p></div></div>'''
        detail_url = "https://www.xn--almudvar-f1a.es/ayudas-y-subvenciones/-/asset_publisher/X/content/id/77"
        detail = '''<div class="journal-content-article"><div class="template"><div class="text"><p>Descripción completa.</p></div>
          <div class="documents-wrapper"><a href="/documents/77/bases.pdf">Bases</a></div></div></div>'''
        pages = {"https://www.xn--almudvar-f1a.es/ayudas-y-subvenciones": listing, detail_url: detail}
        rows, snapshots, truncated = crawl_subsidy_board(fetch=lambda url: pages[url])
        self.assertFalse(truncated)
        self.assertEqual(len(snapshots), 2)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-10-01")
        self.assertEqual(rows[0]["categoria"], "Convocatoria de subvenciones")
        self.assertEqual(rows[0]["descripcion"], "Descripción completa.")
        self.assertEqual(rows[0]["adjuntos"][0]["url"], "https://www.xn--almudvar-f1a.es/documents/77/bases.pdf")


if __name__ == "__main__":
    unittest.main()
