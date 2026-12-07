from __future__ import annotations

import unittest

from municipio.adapters.peraleda_de_la_mata import (
    ARCHIVE_URL,
    _enrich_archive_record,
    parse_archive_page,
    read_municipal_archive,
)
from municipio.gestiona_board import read_board


class PeraledaArchiveTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_absolute_document_link(self):
        listing = '''<div class="card card-horizontal"><span class="card-cell card-cell-content">
          <a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/7744">Convocatoria de pleno ordinario</a>
        </span></div>'''
        records, next_page = parse_archive_page(listing)
        self.assertIsNone(next_page)
        self.assertEqual(len(records), 1)
        record = _enrich_archive_record(records[0], '''<article class="template template-tablon-de-anuncios-detail">
          <div class="text-metadata"><span class="date">7 diciembre 2025</span></div>
          <p>Convocatoria pública de sesión plenaria.</p>
          <a href="/documents/130/convocatoria.pdf">Documento</a></article>''')
        self.assertEqual(record["titulo"], "Convocatoria de pleno ordinario")
        self.assertEqual(record["fecha_publicacion"], "2025-12-07")
        self.assertEqual(record["adjuntos"], [{
            "titulo": "Documento",
            "url": "https://www.peraledadelamata.es/documents/130/convocatoria.pdf",
        }])

    def test_reads_all_archive_pages_and_stops_on_repeated_page(self):
        page1 = '''<div class="card card-horizontal"><a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/1001">Aviso municipal</a></div>
          <a class="next" href="/tablon-de-anuncios?page=2">Siguiente</a>'''
        page2 = '''<div class="card card-horizontal"><a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/1002">Acta del pleno</a></div>'''
        details = {
            "https://www.peraledadelamata.es/tablon-de-anuncios": page1,
            "https://www.peraledadelamata.es/tablon-de-anuncios?page=2": page2,
            "https://www.peraledadelamata.es/tablon-de-anuncios/-/asset_publisher/x/content/id/1001": "<main><p>Texto aviso.</p></main>",
            "https://www.peraledadelamata.es/tablon-de-anuncios/-/asset_publisher/x/content/id/1002": "<main><p>Texto acta.</p></main>",
        }
        visited: list[str] = []

        def fake_fetch(url: str) -> str:
            visited.append(url)
            return details[url]

        result = read_municipal_archive(fetch=fake_fetch)
        self.assertFalse(result.truncated)
        self.assertEqual(result.clicks, 1)
        self.assertEqual([row["documento_id"] for row in result.anuncios], ["1001", "1002"])
        self.assertEqual(visited[0], ARCHIVE_URL)
        self.assertEqual(visited[1], "https://www.peraledadelamata.es/tablon-de-anuncios/-/asset_publisher/x/content/id/1001")
        self.assertEqual(visited[2], "https://www.peraledadelamata.es/tablon-de-anuncios?page=2")

    def test_gestiona_board_follows_show_more_page(self):
        first_id = "86bc72da-c95e-4796-9f84-e63e5d434c1e"
        second_id = "5e5db987-805e-4ed1-a617-8d6840ad55c2"

        def row(doc_id: str, title: str) -> str:
            return (f'<tr><td class="class_name">{title}</td>'
                    f'<td><a href="/preview-document/{doc_id}">documento</a></td></tr>')

        first = ('<table>' + row(first_id, "Acta de pleno") + '</table>'
                 '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>')
        second = '<table>' + row(second_id, "Convocatoria de empleo") + '</table>'

        def fake_fetch(request):
            return first if request.full_url.endswith("/board/") else second

        result = read_board("https://peraledadelamata.sedelectronica.es/board/",
                            fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})


if __name__ == "__main__":
    unittest.main()
