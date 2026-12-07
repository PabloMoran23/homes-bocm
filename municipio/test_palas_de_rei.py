"""Deterministic tests for Palas de Rei's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


BOARD = "https://palasderei.sedelectronica.es/board/"


def row(doc_id: str, title: str, category: str, published: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">12/2026</td>
      <td class="class_folderName">Procedemento municipal</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Descrición do aviso</td>
      <td class="class_dateFrom">{published}</td>
    </tr>'''


class PalasDeReiBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved_with_source_metadata(self) -> None:
        page = row("11111111-1111-4111-8111-111111111111", "Aviso de auga", "Anuncios", "03/12/2026")
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Aviso de auga")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertTrue(notice["url"].startswith("https://palasderei.sedelectronica.es/preview-document/"))

    def test_reads_all_pages_and_deduplicates(self) -> None:
        doc_a = "11111111-1111-4111-8111-111111111111"
        doc_b = "22222222-2222-4222-8222-222222222222"
        page_one = row(doc_a, "Acta municipal", "Organización", "03/12/2026") + '''
          <a class="more_results" onclick="wicketAjaxGet('../?page=2')">Mostrar más</a>'''
        page_two = row(doc_a, "Acta municipal", "Organización", "03/12/2026") + row(
            doc_b, "Anuncio de subvención", "Anuncios", "02/12/2026"
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return page_one if len(requests) == 1 else page_two

        result = read_board(BOARD, fetch=fetch, delay_s=0)
        self.assertEqual(len(requests), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertFalse(result.truncated)
        self.assertEqual({notice["documento_id"] for notice in result.anuncios}, {doc_a, doc_b})


if __name__ == "__main__":
    unittest.main()
