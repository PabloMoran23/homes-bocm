"""Deterministic parser and pagination checks for Brazatortas notices."""
import unittest
from unittest.mock import patch
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.brazatortas import BrazatortasAyuntamientoAdapter


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_dateFrom">07/12/2026</td>
    <td class="class_description">Publicación municipal</td>
    <td><a href="/preview-document/{doc_id}">Documento</a></td></tr>'''


class BrazatortasNoticeTests(unittest.TestCase):
    def test_non_urbanism_notice_preserves_source_fields(self):
        page = _row("11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo", "Empleo")
        rows = parse_rows(page, "https://brazatortas.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Bases bolsa de empleo")
        self.assertEqual(rows[0]["categoria"], "Empleo")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-07")
        self.assertTrue(rows[0]["url"].startswith("https://brazatortas.sedelectronica.es/preview-document/"))

    def test_shared_reader_follows_wicket_pagination(self):
        first = f'''<table>{_row("11111111-1111-4111-8111-111111111111", "Bases bolsa de empleo")}</table>
        <a class="more_results" id="more1" href="#" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = f'''<table>{_row("22222222-2222-4222-8222-222222222222", "Acta de pleno")}</table>'''
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://brazatortas.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(result.anuncios[1]["titulo"], "Acta de pleno")

    def test_diputacion_gap_keeps_gestiona_rows_and_marks_truncated(self):
        adapter = BrazatortasAyuntamientoAdapter("brazatortas")
        gestiona = type("Result", (), {
            "anuncios": [{"id": "stable-1", "titulo": "Aviso municipal"}],
            "clicks": 0,
            "truncated": False,
        })()
        with patch("municipio.adapters.brazatortas.read_board", return_value=gestiona), patch(
            "municipio.adapters.brazatortas._read_diputacion_board", side_effect=RuntimeError("offline")
        ):
            result = adapter.read_anuncios("https://brazatortas.sedelectronica.es/board/")
        self.assertEqual(result.anuncios, gestiona.anuncios)
        self.assertTrue(result.truncated)


if __name__ == "__main__":
    unittest.main()
