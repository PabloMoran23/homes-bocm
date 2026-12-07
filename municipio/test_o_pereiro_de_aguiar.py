from __future__ import annotations

import unittest
from html import escape
from urllib.request import Request

from municipio.adapters.o_pereiro_de_aguiar import (
    OPereiroDeAguiarAdapter,
    _rest_posts,
    parse_municipal_archive,
)
from municipio.gestiona_board import read_board


BOARD = "https://concellopereiro.sedelectronica.gal/board/"


def row(doc_id: str, title: str, category: str, procedure: str = "") -> str:
    return f'''<tr><td class="class_name"><a href="{BOARD.rstrip('/')}/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-2026/01</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicación municipal</td>
    <td class="class_dateFrom">04/12/2026</td></tr>'''


class OPereiroDeAguiarTests(unittest.TestCase):
    def test_adapter_uses_official_board(self):
        adapter = OPereiroDeAguiarAdapter("o-pereiro-de-aguiar")
        self.assertEqual(adapter.base_url, "https://pereiro.gal")
        self.assertTrue(callable(adapter.read_anuncios))

    def test_non_urbanism_employment_notice_is_retained(self):
        html = "<table>" + row(
            "330b94ce-b5af-489f-9d03-31f5a7c6b922",
            "Lista provisional do proceso selectivo de auxiliar administrativo",
            "Emprego público",
            "Selección de persoal",
        ) + "</table>"
        def fetch(_request: Request) -> str:
            return html

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertIn("proceso selectivo", notice["titulo"])
        self.assertEqual(notice["categoria"], "Emprego público")
        self.assertEqual(notice["procedimiento"], "Selección de persoal")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_reader_follows_pagination_and_deduplicates(self):
        first = (
            "<table>" + row("330b94ce-b5af-489f-9d03-31f5a7c6b922", "Aviso de exposición pública", "Outros")
            + "</table><div class=\"more_results\" id=\"pager\"><button onclick=\"wicketAjaxGet('/next',null)\"></button></div>"
        )
        second_row = row("430b94ce-b5af-489f-9d03-31f5a7c6b923", "Aprobación inicial da modificación de crédito", "Facenda")
        second = (
            "<ajax-response><component id=\"results\">&lt;table&gt;" + escape(second_row)
            + "&lt;/table&gt;</component><component id=\"pager\">"
            "&lt;div id=\"pager\" style=\"display:none\"&gt;&lt;/div&gt;"
            "</component></ajax-response>"
        )
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(
            {notice["titulo"] for notice in result.anuncios},
            {"Aviso de exposición pública", "Aprobación inicial da modificación de crédito"},
        )

    def test_municipal_archive_keeps_non_urbanism_notices_and_documented_dates(self):
        page = '''<article class="elementor-post post-123 post type-post">
          <div class="elementor-post__badge">Emprego público</div>
          <h3 class="elementor-post__title"><a href="https://pereiro.gal/listaxe-provisional/">Listaxe provisional do proceso selectivo</a></h3>
          <span class="elementor-post-date">4 de Decembro de 2026</span>
        </article>'''
        records = parse_municipal_archive(page)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["categoria"], "Emprego público")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(records[0]["url"], "https://pereiro.gal/listaxe-provisional/")
        self.assertTrue(records[0]["id"].startswith("pereiro-web-"))

    def test_archive_detail_preserves_attachment_and_expediente(self):
        post = {
            "id": 123,
            "date": "2026-12-04T10:00:00",
            "link": "https://pereiro.gal/aviso/",
            "title": {"rendered": "Aviso municipal"},
            "content": {"rendered": "<p>Expediente: 42/2026</p><a href='/wp-content/uploads/aviso.pdf'>Documento</a>"},
        }
        card = {"https://pereiro.gal/aviso/": {"categoria": "Anuncios"}}
        record = _rest_posts(post, card)
        self.assertEqual(record["expediente"], "42/2026")
        self.assertEqual(record["adjuntos"], ["https://pereiro.gal/wp-content/uploads/aviso.pdf"])
        self.assertEqual(record["fecha_publicacion"], "2026-12-04")


if __name__ == "__main__":
    unittest.main()
