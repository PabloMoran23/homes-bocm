"""Deterministic tests for the Aldeanueva de la Vera Gestiona board setup."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board
from municipio.adapters.aldeanueva_de_la_vera import _article_links, _parse_article


BOARD = "https://aldeanuevadelavera.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, publication: str) -> str:
    return f"""<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-2026/01</td>
    <td class="class_folderName">Secretaría</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción pública</td>
    <td class="class_dateFrom">{publication}</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>"""


class AldeanuevaDeLaVeraBoardTests(unittest.TestCase):
    def test_parses_official_municipal_archive_article_and_attachment(self):
        listing = '''<div class="card"><a class="card-title" href="/tablon-de-anuncios/-/asset_publisher/x/content/id/31873550">BOP-2026-4913 - Aprobación Plan Municipal</a></div>'''
        item = _article_links(listing)[0]
        detail = '''<div class="asset-full-content"><p>BOP-2026-4913 - Aprobación Plan Municipal. 21 octubre 2026</p><p><a href="https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-4913">Boletín oficial</a></p></div>'''
        notice = _parse_article(detail, item)
        self.assertEqual(notice["id"], "aldeanueva-tablon-web-31873550")
        self.assertEqual(notice["fecha_publicacion"], "2026-10-21")
        self.assertEqual(notice["expediente"], "BOP-2026-4913")
        self.assertEqual(notice["adjuntos"][0]["url"], "https://bop.dip-caceres.es/bop/services/anuncios/contenidoPdfIdAnuncio?csv=BOP-2026-4913")

    def test_includes_non_urbanism_notice_and_source_metadata(self):
        page = '<table>' + row(
            "11111111-1111-1111-1111-111111111111",
            "Convocatoria de empleo público",
            "Empleo",
            "03/02/2026",
        ) + "</table>"
        records = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(records.anuncios), 1)
        notice = records.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo público")
        self.assertEqual(notice["categoria"], "Empleo")
        self.assertEqual(notice["fecha_publicacion"], "2026-02-03")
        self.assertEqual(notice["expediente"], "EXP-2026/01")
        self.assertEqual(notice["url"], "https://aldeanuevadelavera.sedelectronica.es/preview-document/11111111-1111-1111-1111-111111111111")
        self.assertFalse(records.truncated)

    def test_reads_more_results_page(self):
        first = '<table>' + row(
            "11111111-1111-1111-1111-111111111111", "Aviso municipal", "General", "01/02/2026"
        ) + "</table><a class=\"more_results\" onclick=\"wicketAjaxGet('/board/page2')\">Mostrar más</a>"
        second = '<table>' + row(
            "22222222-2222-2222-2222-222222222222", "Bases de ayuda municipal", "Subvenciones", "04/02/2026"
        ) + "</table>"
        pages = [first, second]
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["categoria"], "Subvenciones")
        self.assertEqual(len(requests), 2)


if __name__ == "__main__":
    unittest.main()
