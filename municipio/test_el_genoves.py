"""Deterministic contract tests for El Genovés's Gestiona notice board."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, category: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">01/12/2026</td>'
        '<a href="/preview-document/' + document_id + '">Documento</a></tr>'
    )


class ElGenovesBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_without_filtering(self) -> None:
        doc_id = "6141d4a4-b6ac-4001-a93d-dc98485f1e88"
        page = '<table>' + _row(doc_id, "Convocatoria de empleo", "Ocupación pública") + '</table>'
        result = read_board(
            "https://genoves.sedelectronica.es/board/",
            fetch=lambda request: page,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Convocatoria de empleo")
        self.assertEqual(notice["categoria"], "Ocupación pública")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-01")
        self.assertEqual(notice["url"], f"https://genoves.sedelectronica.es/preview-document/{doc_id}")

    def test_reads_all_pages_until_no_more_control(self) -> None:
        first = (
            '<table>' + _row("6141d4a4-b6ac-4001-a93d-dc98485f1e88", "Regla de prueba", "Normativa") + '</table>'
            '<a class="more_results" onclick="wicketAjaxGet(\'/next-page\', null, null, null)">Mostrar más</a>'
        )
        second = '<table>' + _row("2f1f54ec-8340-4e3c-9970-9ebfe763b508", "Aviso cultural", "Anuncios") + '</table>'
        calls: list[str] = []

        def fetch(request: urllib.request.Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(
            "https://genoves.sedelectronica.es/board/",
            fetch=fetch,
            delay_s=0,
            sleep=lambda _: None,
        )
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([x["titulo"] for x in result.anuncios], ["Regla de prueba", "Aviso cultural"])


if __name__ == "__main__":
    unittest.main()
