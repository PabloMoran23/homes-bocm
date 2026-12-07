"""Deterministic parser and pagination checks for Belmonte's Gestiona board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.belmonte import BelmonteAyuntamientoAdapter, MIRROR_BOARD
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://belmonte.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str, procedure: str) -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">Descripción de {title}</td>
    <td class="class_dateFrom">03/12/2026</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class BelmonteBoardTests(unittest.TestCase):
    def test_diputacion_mirror_article_has_stable_notice_id(self):
        html = '''<div class="item-page"><article><h2 class="item-title">
        <a href="/index.php/notice/123">Aviso municipal de agua</a></h2>
        <p>Publicado el 04/12/2026</p></article></div>'''
        rows = BelmonteAyuntamientoAdapter._parse_mirror(html, MIRROR_BOARD)
        self.assertEqual(len(rows), 1)
        self.assertTrue(rows[0]["id"].startswith("belmonte-dipucuenca-"))
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")

    def test_non_urbanism_notice_preserves_source_fields(self):
        html = _row(
            "11111111-1111-4111-8111-111111111111",
            "Bando sobre el suministro de agua",
            "Bandos",
            "Campañas de Imagen y Promoción",
        )
        rows = parse_rows(html, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["procedimiento"], "Campañas de Imagen y Promoción")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-03")

    def test_reader_follows_next_page_and_returns_union(self):
        first = _row(
            "11111111-1111-4111-8111-111111111111",
            "Aviso municipal",
            "Anuncios",
            "Información Pública",
        ) + '''<a class="more_results" href="#" onclick="wicketAjaxGet('/next-page')">Más</a>'''
        second = _row(
            "22222222-2222-4222-8222-222222222222",
            "Convocatoria de empleo",
            "Empleo Público",
            "Selecciones de Personal",
        )
        calls: list[str] = []

        def fake_fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["categoria"] for x in result.anuncios], ["Anuncios", "Empleo Público"])


if __name__ == "__main__":
    unittest.main()
