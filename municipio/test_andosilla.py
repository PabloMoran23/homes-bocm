"""Deterministic tests for Andosilla's shared Gestiona notice reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://andosilla.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str, procedure: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">Anuncios</td>
      <td class="class_description">{title} description</td>
      <td class="class_dateFrom">{date}</td>
    </tr>'''


def _page(rows: str, more: bool = False) -> str:
    button = (
        '<div class="more_results" id="pager"><button '
        'onclick="wicketAjaxGet(\'../?page-token\',null,null)">Mostrar más</button></div>'
        if more else ""
    )
    return f'<table class="AdvertisementBoardListPanel"><tbody>{rows}</tbody></table>{button}'


class AndosillaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_with_source_metadata(self):
        notice_id = "84604705-5075-45f8-9130-675e05d97aad"
        html = _page(_row(notice_id, "Notificaciones de procedimiento ejecutivo", "04/12/2026", "Procedimiento Genérico"))
        result = read_board(BOARD, fetch=lambda request: html, sleep=lambda _: None)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Notificaciones de procedimiento ejecutivo")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["url"], f"https://andosilla.sedelectronica.es/preview-document/{notice_id}")

    def test_follows_more_and_deduplicates_across_pages(self):
        first_id = "84604705-5075-45f8-9130-675e05d97aad"
        second_id = "8aa0d7da-1551-444b-943b-ea740cce9b12"
        pages = [
            _page(_row(first_id, "Aviso general", "04/12/2026", "Procedimiento Genérico"), more=True),
            _page(_row(first_id, "Aviso general", "04/12/2026", "Procedimiento Genérico") +
                  _row(second_id, "Aprobación de plan especial", "03/12/2026", "Planeamiento")),
        ]
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return pages.pop(0)

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(requested), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-03")
        self.assertEqual(result.anuncios[1]["procedimiento"], "Planeamiento")


if __name__ == "__main__":
    unittest.main()
