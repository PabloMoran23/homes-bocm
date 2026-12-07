"""Deterministic tests for Argoños notice capture using the shared reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.argonos import ArgonosAyuntamientoAdapter
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://aytoargonos.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
<td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
<td class="class_boardCategory">{category}</td><td class="class_description">Publicación municipal</td>
<td class="class_dateFrom">{date}</td></tr>'''


def _page(row: str, more: bool) -> str:
    pager = ('<div id="pager"><a class="more_results" '
             'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a></div>') if more else ""
    return f'<table>{row}</table>{pager}'


class ArgonosBoardTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_with_original_metadata(self):
        page = _page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de pleno", "Órganos de gobierno", "04/12/2026"), False)
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de pleno")
        self.assertEqual(rows[0]["categoria"], "Órganos de gobierno")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertTrue(rows[0]["url"].startswith("https://aytoargonos.sedelectronica.es/preview-document/"))

    def test_captures_general_municipal_notice_section_without_topic_filter(self):
        page = '''<section class="et_pb_post_slider"><div class="et_pb_slide et_pb_post_slide-712">
          <h2 class="et_pb_slide_title"><a href="https://ayuntamientoargonos.es/municipal-item/">Aviso municipal</a></h2>
          <div class="et_pb_slide_content">Contenido de aviso</div></div></section>'''
        rows = ArgonosAyuntamientoAdapter.parse_homepage_announcements(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Aviso municipal")
        self.assertEqual(rows[0]["descripcion"], "Contenido de aviso")
        self.assertEqual(rows[0]["url"], "https://ayuntamientoargonos.es/municipal-item/")

    def test_extracts_published_date_category_description_and_attachment(self):
        page = '''<article class="et_pb_post category-noticias-ayto">
          <div class="post-meta"><span class="published">Jun 4, 2026</span></div>
          <div class="entry-content"><p>Public notice details.</p>
          <a href="https://ayuntamientoargonos.es/wp-content/uploads/notice.pdf">PDF</a></div></article>'''
        row = ArgonosAyuntamientoAdapter.parse_article(page)
        self.assertEqual(row["fecha_publicacion"], "2026-06-04")
        self.assertEqual(row["categoria"], "noticias-ayto")
        self.assertEqual(row["descripcion"], "Public notice details. PDF")
        self.assertEqual(row["adjuntos"][0]["url"], "https://ayuntamientoargonos.es/wp-content/uploads/notice.pdf")

    def test_discovers_public_archive_pagination(self):
        page = '''<article class="et_pb_post post-123 category-noticias-ayto">
          <h2 class="entry-title"><a href="https://ayuntamientoargonos.es/post/">Older notice</a></h2>
          <p class="post-meta"><span class="published">Nov 13, 2026</span></p>
        </article><div class="pagination">
          <a href="https://ayuntamientoargonos.es/category/noticias-ayto/page/2/">« Entradas más antiguas</a>
          <a href="https://ayuntamientoargonos.es/category/noticias-ayto/page/4/">Entradas siguientes »</a></div>'''
        rows, next_page = ArgonosAyuntamientoAdapter.parse_archive_page(
            page, "https://ayuntamientoargonos.es/category/noticias-ayto/"
        )
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-11-13")
        self.assertEqual(rows[0]["categoria"], "noticias-ayto")
        self.assertEqual(next_page, "https://ayuntamientoargonos.es/category/noticias-ayto/page/2/")

    def test_reads_and_deduplicates_multiple_pages(self):
        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        first = _page(_row(first_id, "Convocatoria de pleno", "Órganos de gobierno", "04/12/2026"), True)
        second_row = _row(second_id, "Aprobación de presupuesto", "Presupuesto", "05/12/2026")
        second = ('<ajax-response><component id="results"><![CDATA[' +
                  _page(second_row, False) +
                  ']]></component><component id="pager"><![CDATA[<div id="pager" style="display:none"></div>]]></component></ajax-response>')
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["documento_id"] for row in result.anuncios], [first_id, second_id])
        self.assertEqual(result.anuncios[1]["categoria"], "Presupuesto")


if __name__ == "__main__":
    unittest.main()
