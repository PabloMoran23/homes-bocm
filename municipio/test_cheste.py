"""Deterministic tests for Cheste's shared Gestiona notice capture."""
from __future__ import annotations

import unittest
from urllib.request import Request
from unittest.mock import patch

from municipio.adapters.cheste import ChesteAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, category: str, date: str = "03/12/2026") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="/preview-document/{doc_id}">{title}</a></td>'
        f'<td class="class_folderCode">{doc_id[:8]}/2026</td>'
        '<td class="class_folderName">Selecciones de Personal y Provisiones de Puestos</td>'
        f'<td class="class_boardCategory">{category}</td>'
        f'<td class="class_description">Publicación: {title}</td>'
        f'<td class="class_dateFrom">{date}</td></tr>'
    )


class ChesteNoticeReaderTests(unittest.TestCase):
    def test_captures_non_urbanism_notice_and_explicit_metadata(self) -> None:
        page = (
            '<table><tbody>'
            + _row("39256441-0975-4106-bdd3-027abcec030d", "Bolsa de Administrativos C1", "Empleo Público")
            + '</tbody></table><div class="pager" id="pager"><a class="more_results" '
              'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>'
        )
        result = read_board("https://cheste.sedelectronica.es/board/", fetch=lambda request: page,
                            sleep=lambda delay: None)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Bolsa de Administrativos C1")
        self.assertEqual(notice["categoria"], "Empleo Público")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-03")
        self.assertEqual(notice["url"], "https://cheste.sedelectronica.es/preview-document/39256441-0975-4106-bdd3-027abcec030d")

    def test_follows_pagination_and_deduplicates_rows(self) -> None:
        first = (
            '<table><tbody>'
            + _row("39256441-0975-4106-bdd3-027abcec030d", "Bolsa Administrativos C1", "Empleo Público")
            + '</tbody></table><div class="pager" id="pager"><a class="more_results" '
              'onclick="wicketAjaxGet(\'/next\')">Mostrar más</a></div>'
        )
        second = (
            '<ajax-response><component id="table"><![CDATA['
            '<table><tbody>'
            + _row("30356441-0975-4106-bdd3-027abcec030d", "Subvención deportiva", "Ayudas y Subvenciones")
            + '</tbody></table>'
            ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        requests: list[Request] = []

        def fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board("https://cheste.sedelectronica.es/board/", fetch=fetch,
                            sleep=lambda delay: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios},
                         {"Bolsa Administrativos C1", "Subvención deportiva"})

    def test_adapter_delegates_to_shared_reader(self) -> None:
        adapter = ChesteAyuntamientoAdapter("cheste", {"request_delay_s": 0})
        expected = object()
        with patch("municipio.adapters.cheste.read_board", return_value=expected) as reader:
            result = adapter.read_anuncios("https://cheste.sedelectronica.es/board/")
        self.assertIs(result, expected)
        reader.assert_called_once()


if __name__ == "__main__":
    unittest.main()
