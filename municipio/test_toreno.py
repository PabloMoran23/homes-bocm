from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.toreno import PLAN_PDF, TorenoAyuntamientoAdapter, parse_plan
from municipio.gestiona_board import parse_rows, read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">documento</a></td></tr>'
    )


class TorenoNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        board = "https://toreno.sedelectronica.es/board/"
        parsed = parse_rows(_row("00000000-0000-0000-0000-000000000001", "Bases bolsa temporal", "Empleo Público"), board)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Bases bolsa temporal")
        self.assertEqual(parsed[0]["categoria"], "Empleo Público")

    def test_shared_reader_follows_additional_page(self):
        board = "https://toreno.sedelectronica.es/board/"
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000001", "Aviso municipal") + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = '<table>' + _row("00000000-0000-0000-0000-000000000002", "Bases de ayuda") + '</table>'
        responses = iter((first, second))
        requests = []

        def fetch(request: Request) -> str:
            requests.append(request.full_url)
            return next(responses)

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)

    def test_planning_record_uses_explicit_date_and_official_document(self):
        html = (
            '<td>Publicación BOCYL 08/11/2011</td>'
            f'<a href="{PLAN_PDF}">Descargar PDF</a>'
        )
        record = parse_plan(html)
        self.assertEqual(record["fecha_publicacion"], "2011-11-08")
        self.assertEqual(record["url_documento"], PLAN_PDF)
        self.assertIsNone(record["fecha"])

    def test_official_archive_page_exposes_next_page_and_non_urbanism_post(self):
        html = """
        <div class="post-item category-tablon-de-anuncios">
          <div class="post-title"><a href="https://toreno.net/aviso-alcaldia/">Aviso de alcaldía</a></div>
          <span class="date">7 junio 2024</span><div class="post-excerpt">Aviso municipal.</div>
        </div>
        <a class="next_page" href="/noticias/tablon-de-anuncios/page/2/">Next page</a>
        """
        rows, next_page = TorenoAyuntamientoAdapter.parse_archive(html, "https://toreno.net/noticias/tablon-de-anuncios/")
        self.assertEqual(rows[0]["titulo"], "Aviso de alcaldía")
        self.assertEqual(rows[0]["fecha_publicacion"], "2024-06-07")
        self.assertEqual(next_page, "https://toreno.net/noticias/tablon-de-anuncios/page/2/")

    def test_bandos_are_captured_with_the_document_link(self):
        html = """
        <table><tr><td>Bando 25.07.2019 - Limpieza de fincas urbanas</td>
        <td><a href="https://toreno.net/wp-content/uploads/2019/07/bando.pdf">Descargar PDF</a></td></tr></table>
        """
        rows = TorenoAyuntamientoAdapter.parse_bandos(html, "https://toreno.net/bandos/")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2019-07-25")
        self.assertEqual(rows[0]["adjuntos"], ["https://toreno.net/wp-content/uploads/2019/07/bando.pdf"])

    def test_archive_post_details_keep_published_attachment(self):
        html = """
        <div class="the_content_wrapper"><p>Texto completo del anuncio.</p>
        <a href="https://toreno.net/wp-content/uploads/2024/01/anuncio.pdf">Descarga</a></div>
        """
        description, attachments = TorenoAyuntamientoAdapter.parse_post_details(html, "https://toreno.net/anuncio/")
        self.assertIn("Texto completo del anuncio", description)
        self.assertEqual(attachments, ["https://toreno.net/wp-content/uploads/2024/01/anuncio.pdf"])


if __name__ == "__main__":
    unittest.main()
