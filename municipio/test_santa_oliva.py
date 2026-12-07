"""Deterministic parser tests for Santa Oliva's shared Gestiona reader."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board

BOARD = "https://santaoliva.eadministracio.cat/board/"


def _row(doc_id: str, title: str, procedure: str, category: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://santaoliva.eadministracio.cat/preview-document/{doc_id}" title="{title}">{title}</a></td>
    <td class="class_folderCode">{doc_id}/2026</td><td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">{title} text</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class SantaOlivaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_catalog_metadata(self):
        page = '<table>' + _row(
            "11111111-1111-4111-8111-111111111111", "Oferta d'ocupació pública", "Selecció de personal", "Recursos humans", "03/11/2026"
        ) + '</table>'
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Oferta d'ocupació pública")
        self.assertEqual(notice["procedimiento"], "Selecció de personal")
        self.assertEqual(notice["categoria"], "Recursos humans")
        self.assertEqual(notice["fecha_publicacion"], "2026-11-03")
        self.assertTrue(notice["id"].startswith("gestiona-"))

    def test_follows_wicket_pagination_and_deduplicates_rows(self):
        first = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222", "Edicte de personal", "Personal", "Anuncis", "04/11/2026"
        ) + '</table><a class="more_results" onclick="wicketAjaxGet(\'../?x=next\')">Mostrar más</a>'
        second = '<table>' + _row(
            "22222222-2222-4222-8222-222222222222", "Edicte de personal", "Personal", "Anuncis", "04/11/2026"
        ) + _row(
            "33333333-3333-4333-8333-333333333333", "Aprovació ordenança fiscal", "Ordenances", "Anuncis", "05/11/2026"
        ) + '</table>'
        calls = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {"Edicte de personal", "Aprovació ordenança fiscal"})


if __name__ == "__main__":
    unittest.main()
