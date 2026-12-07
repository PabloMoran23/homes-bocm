from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.as_neves import _archive_rows, _read_archive_detail
from municipio.anuncio_clase import clasificar
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedemento Xenérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + title + '</td>'
        '<td class="class_dateFrom">02/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


def _board_page(rows: str, more: bool) -> str:
    marker = '<div class="more_results"><a onclick="wicketAjaxGet(\'../?session=next\')">Mostrar más</a></div>' if more else ""
    return '<html><body><div class="board">' + rows + marker + "</div></body></html>"


class AsNevesNoticeTests(unittest.TestCase):
    def test_wicket_pagination_keeps_non_urbanism_notices(self):
        pages = [
            _board_page(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de emprego", "Emprego"), True),
            _board_page(_row("00000000-0000-0000-0000-000000000002", "Concesión de axuda para actividades culturais", "Axudas e Subvencións"), True),
            _board_page(_row("00000000-0000-0000-0000-000000000003", "Bando sobre horarios de residuos", "Bandos"), False),
        ]
        requests_seen: list[urllib.request.Request] = []

        def fake_fetch(request: urllib.request.Request) -> str:
            requests_seen.append(request)
            return pages[len(requests_seen) - 1]

        result = read_board("https://concelloasneves.sedelectronica.gal/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 3)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["Convocatoria de emprego", "Concesión de axuda para actividades culturais", "Bando sobre horarios de residuos"],
        )
        self.assertEqual(len({row["id"] for row in result.anuncios}), 3)
        # This source keeps the same AJAX callback URL while the session advances.
        self.assertEqual(requests_seen[1].full_url, requests_seen[2].full_url)

    def test_archive_parser_keeps_non_planning_post_and_explicit_date(self):
        page = '''<article><h2 class="entry-title"><a href="/convocatoria-subvencion/">Convocatoria de subvención</a></h2>
        <time datetime="2026-03-04T10:00:00+00:00">4 marzo</time>
        <div class="entry-summary">Bases da convocatoria.</div></article>'''
        rows = _archive_rows(page, "https://asneves.gal/anuncios-e-licitacions/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de subvención")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-03-04")
        self.assertEqual(rows[0]["descripcion"], "Bases da convocatoria.")
        self.assertEqual(clasificar(rows[0])["clase"], "subvencion")
        self.assertTrue(rows[0]["id"].startswith("asneves-web-"))

    def test_archive_detail_adds_attachments_and_preserves_a_missing_date(self):
        row = {"url": "https://asneves.gal/bando/", "adjuntos": []}
        page = '''<div class="entry-content"><a href="/bando.pdf">Bando</a><a href="/bando.pdf">Copia</a></div>
        <time datetime="2026-02-31"></time>'''
        self.assertTrue(_read_archive_detail(row, lambda _: page))
        self.assertEqual(row["adjuntos"], [{"titulo": "Bando", "url": "https://asneves.gal/bando.pdf"}])
        self.assertNotIn("fecha_publicacion", row)


if __name__ == "__main__":
    unittest.main()
