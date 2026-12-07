"""Deterministic contract tests for Valdelacalzada's official notice capture."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


BOARD = "https://valdelacalzada.sedelectronica.es/board/"


def _row(doc_id: str, title: str, category: str = "Anuncios") -> str:
    return f'''<tr><td class="class_name"><a href="/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td><td class="class_folderName">Procedimiento Genérico</td>
    <td class="class_boardCategory">{category}</td><td class="class_description">Publicado</td>
    <td class="class_dateFrom">02/12/2026</td></tr>'''


class ValdelacalzadaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        first = f'''<table>{_row('00000000-0000-0000-0000-000000000001', 'Aviso servicio de agua')}
        </table><a class="more_results" onclick="wicketAjaxGet('/next-page')">Mostrar más</a>'''
        second = (
            '<ajax-response><component id="page"><![CDATA['
            f'<table>{_row("00000000-0000-0000-0000-000000000002", "Convocatoria de empleo")}</table>'
            ']]></component></ajax-response>'
        )
        responses = iter((first, second))
        requests_seen = []

        def fetch(request):
            requests_seen.append(request.full_url)
            return next(responses)

        result = read_board(BOARD, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Aviso servicio de agua", "Convocatoria de empleo",
        ])
        self.assertEqual(result.anuncios[0]["categoria"], "Anuncios")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-02")
        self.assertTrue(result.anuncios[0]["url"].startswith("https://"))

    def test_keeps_undated_notice_without_inventing_a_date(self):
        html = '''<table><tr><td class="class_name">Aviso municipal</td>
        <td class="class_folderName">Procedimiento Genérico</td></tr></table>'''
        from municipio.gestiona_board import parse_rows

        row = parse_rows(html, BOARD)[0]
        self.assertNotIn("fecha_publicacion", row)
        self.assertEqual(row["url"], BOARD)


if __name__ == "__main__":
    unittest.main()
