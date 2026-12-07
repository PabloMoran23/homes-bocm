"""Deterministic contract tests for the Comares Gestiona board configuration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://comares.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr>
      <td class="class_name"><a href="https://comares.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">{category}</td><td class="class_description">Descripción</td>
      <td class="class_dateFrom">04/12/2026</td></tr>'''


class ComaresBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_kept_with_source_metadata(self):
        doc_id = "6831fef5-7fdc-4607-a229-0d47a997a38d"
        page = '<table class="AdvertisementBoardListPanel">' + row(doc_id, "Convocatoria de pleno", "Órganos de gobierno") + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de pleno")
        self.assertEqual(notice["categoria"], "Órganos de gobierno")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["expediente"], "EXP/1")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertTrue(notice["url"].startswith("https://comares.sedelectronica.es/preview-document/"))

    def test_multiple_pages_are_deduplicated_and_followed(self):
        first_id = "6831fef5-7fdc-4607-a229-0d47a997a38d"
        next_id = "5561379f-7248-4898-9ddd-a415ef45e519"
        first = '<table class="AdvertisementBoardListPanel">' + row(first_id, "Aviso") + '''</table>
          <a class="more_results" id="pager" href="#" onclick="wicketAjaxGet('/next')">Más</a>'''
        second = '<table class="AdvertisementBoardListPanel">' + row(first_id, "Aviso") + row(next_id, "Ordenanza") + '</table>'
        calls = []
        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else '<ajax-response><component id="id">' + second + '</component></ajax-response>'
        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(calls), 2)


if __name__ == "__main__":
    unittest.main()
