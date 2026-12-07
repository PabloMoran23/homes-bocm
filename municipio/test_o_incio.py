from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://concellooincio.sedelectronica.gal/board/"


def _row(doc_id: str, title: str, procedure: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:4]}/2026</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">Bandos</td>
    <td class="class_description">Publicado para consulta</td>
    <td class="class_dateFrom">{date}</td></tr>
    '''


class OIncioGestionaBoardTests(unittest.TestCase):
    def test_parse_non_urbanism_notice_preserves_metadata(self) -> None:
        page = _row("11111111-1111-4111-8111-111111111111", "BANDO XANTAR NA CASA",
                    "Procedemento Xenérico", "17/10/2025")
        rows = parse_rows(page, BOARD)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "BANDO XANTAR NA CASA")
        self.assertEqual(rows[0]["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(rows[0]["categoria"], "Bandos")
        self.assertEqual(rows[0]["fecha_publicacion"], "2025-10-17")
        self.assertEqual(rows[0]["url"], "https://concellooincio.sedelectronica.gal/preview-document/11111111-1111-4111-8111-111111111111")

    def test_reader_follows_show_more_and_deduplicates(self) -> None:
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        initial = _row(first_id, "BANDO XANTAR NA CASA", "Procedemento Xenérico", "17/10/2025")
        initial += '''<a class="more_results" href="#" onclick="wicketAjaxGet('/board?x=1')">Mostrar máis</a>'''
        second = _row(second_id, "ANUNCIO DE EMPREGO", "Selección de persoal", "01/02/2026")
        requested: list[str] = []

        def fake_fetch(request: Request) -> str:
            requested.append(request.full_url)
            return initial if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fake_fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})
        self.assertTrue(any(row["titulo"] == "BANDO XANTAR NA CASA" for row in result.anuncios))


if __name__ == "__main__":
    unittest.main()
