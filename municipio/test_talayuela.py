from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.talayuela import parse_planning_index
from municipio.gestiona_board import read_board


def _board_row(title: str, document_id: str, category: str = "Anuncios") -> str:
    return (
        '<tr><td class="class_name">'
        f'<a href="https://talayuela.sedelectronica.es/preview-document/{document_id}">{title}</a>'
        '</td><td class="class_folderCode">PLN/2026/16</td>'
        '<td class="class_folderName">Convocatoria de El Pleno</td>'
        f'<td class="class_boardCategory">{category}</td>'
        '<td class="class_description">Sesión ordinaria</td>'
        '<td class="class_dateFrom">24/11/2026</td></tr>'
    )


class TalayuelaAdapterTests(unittest.TestCase):
    def test_sitex_extracts_only_explicit_municipal_rows_and_dates(self):
        html = """
        <table>
          <tr id="figura_11"><td>CC/010/2026</td><td>04/12/2026</td>
            <td>NNSS.R-002.M-053</td><td>Talayuela</td><td>Vigente</td>
            <td><a href="/SITEX/planeamiento?ptofigura=41163">Ver</a></td></tr>
          <tr id="figura_12"><td>CC/020/2026</td><td></td>
            <td>Comarcal</td><td>Talayuela - Rosalejo</td><td>Vigente</td>
            <td><a href="/SITEX/planeamiento?ptofigura=41164">Ver</a></td></tr>
        </table>
        """
        rows = parse_planning_index(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "talayuela-sitex-41163")
        self.assertEqual(rows[0]["fecha_deposito"], "2026-12-04")
        self.assertIsNone(rows[0]["lat"])

    def test_sitex_rejects_missing_register_content(self):
        with self.assertRaisesRegex(ValueError, "rows are missing"):
            parse_planning_index("<html><body>No data</body></html>")

    def test_board_capture_keeps_non_urbanism_notice_and_follows_page(self):
        board_url = "https://talayuela.sedelectronica.es/board/"
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table><tbody>' + _board_row("Anuncio de la convocatoria", first_id)
            + '</tbody></table><a class="more_results" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _board_row("Bando de fiestas", second_id, "Bandos") + '</tbody></table>'
        requested = []

        def fetch(request: Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(board_url, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertIn("Bando de fiestas", [row["titulo"] for row in result.anuncios])
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-11-24")
        self.assertEqual(requested, [board_url, "https://talayuela.sedelectronica.es/next-page"])


if __name__ == "__main__":
    unittest.main()
