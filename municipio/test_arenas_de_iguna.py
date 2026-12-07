"""Deterministic tests for Arenas de Iguña's shared Gestiona board capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://arenasdeiguna.sedelectronica.es/board/"


def _row(doc_id: str, title: str, day: str, description: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}" title="{title}">{title}</a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">Procedimiento Genérico</td>
      <td class="class_boardCategory">Avisos</td>
      <td class="class_description">{description}</td>
      <td class="class_dateFrom">{day}</td>
    </tr>'''


def _board(rows: str, more: bool = False) -> str:
    pager = '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'../?more=1\')">Más</a>' if more else ""
    return f'<table><tbody>{rows}</tbody></table>{pager}'


class ArenasDeIgunaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notice_and_source_metadata(self) -> None:
        page = _board(_row("00000000-0000-0000-0000-000000000001", "Recogida de voluminosos", "14/01/2026", "Calendario anual de recogida"))
        result = read_board(BOARD, fetch=lambda request: page, delay_s=0)

        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "Recogida de voluminosos")
        self.assertEqual(notice["fecha_publicacion"], "2026-01-14")
        self.assertEqual(notice["categoria"], "Avisos")
        self.assertEqual(notice["procedimiento"], "Procedimiento Genérico")
        self.assertEqual(notice["url"], "https://arenasdeiguna.sedelectronica.es/preview-document/00000000-0000-0000-0000-000000000001")

    def test_follows_wicket_pagination_to_hidden_terminal_pager(self) -> None:
        first = _board(_row("00000000-0000-0000-0000-000000000001", "Anuncio inicial", "01/02/2026", "Primera página"), more=True)
        second_row = _row("00000000-0000-0000-0000-000000000002", "Aviso vecinal", "03/02/2026", "Página siguiente")
        response = (
            '<ajax-response><component id="results"><![CDATA[' + second_row +
            ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        requests = []

        def fetch(request):
            requests.append(request)
            return first if len(requests) == 1 else response

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], ["Anuncio inicial", "Aviso vecinal"])


if __name__ == "__main__":
    unittest.main()
