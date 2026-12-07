"""Deterministic tests for Polinyà de Xúquer's Gestiona notice source."""

from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD_URL = "https://polinyadexuquer.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str) -> str:
    return f'''
    <tr>
      <td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
      <td class="class_folderCode">EXP-2026/01</td>
      <td class="class_folderName">Padró Municipal d'Habitants</td>
      <td class="class_boardCategory">{category}</td>
      <td class="class_description">Publicació municipal</td>
      <td class="class_dateFrom">04/12/2026</td>
    </tr>
    '''


class PolinyaGestionaBoardTests(unittest.TestCase):
    def test_parses_non_urbanism_notice_and_original_metadata(self) -> None:
        page = _row(
            "47e882b4-8a4b-4169-a964-56c304f025a3",
            "EDICTE BAIXA OFICI OUSSAMA EZZIAT - MOHAMED HADOU",
            "Edictes",
        )
        [notice] = parse_rows(page, BOARD_URL)

        self.assertEqual(notice["titulo"], "EDICTE BAIXA OFICI OUSSAMA EZZIAT - MOHAMED HADOU")
        self.assertEqual(notice["categoria"], "Edictes")
        self.assertEqual(notice["procedimiento"], "Padró Municipal d'Habitants")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(
            notice["url"],
            "https://polinyadexuquer.sedelectronica.es/preview-document/47e882b4-8a4b-4169-a964-56c304f025a3",
        )

    def test_reads_all_pages_and_deduplicates_rows(self) -> None:
        first_page = (
            _row("47e882b4-8a4b-4169-a964-56c304f025a3", "EDICTE BAIXA PADRÓ", "Edictes")
            + '<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'?page=2\', null)">Més</a></div>'
        )
        second_page = _row(
            "e448b3c4-b89a-4b32-8a0c-2503cfc71a21",
            "ACTA PROCÉS SELECTIU",
            "Anuncis",
        )
        responses = iter((first_page, second_page))
        requests_seen = []

        def fake_fetch(request):
            requests_seen.append(request)
            return next(responses)

        result = read_board(
            BOARD_URL,
            fetch=fake_fetch,
            sleep=lambda _: None,
            delay_s=0,
        )

        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(
            [row["titulo"] for row in result.anuncios],
            ["EDICTE BAIXA PADRÓ", "ACTA PROCÉS SELECTIU"],
        )


if __name__ == "__main__":
    unittest.main()
