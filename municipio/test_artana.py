"""Deterministic tests for Artana's shared Gestiona notice capture."""

import unittest
from urllib.request import Request

from municipio.gestiona_board import read_board


def _row(document_id: str, title: str, procedure: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Public notice description</td>
    <td class="class_dateFrom">03/12/2026</td></tr>
    '''


class ArtanaBoardTests(unittest.TestCase):
    def test_reads_non_urbanism_notice_and_following_page(self):
        first = (
            '<table><tbody>'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatoria de empleo", "Selección de personal")
            + '</tbody></table><a class="more_results" id="pager" '
            'onclick="wicketAjaxGet(\'/board?cursor=next\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("22222222-2222-4222-8222-222222222222", "Aprobación de ordenanza", "Normativa")
            + ']]></component></ajax-response>'
        )
        requests_seen: list[str] = []

        def fetch(request: Request) -> str:
            requests_seen.append(request.full_url)
            return first if len(requests_seen) == 1 else second

        result = read_board(
            "https://artana.sedelectronica.es/board/",
            delay_s=0,
            fetch=fetch,
            sleep=lambda _: None,
        )

        self.assertEqual(len(requests_seen), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatoria de empleo",
            "Aprobación de ordenanza",
        ])
        self.assertEqual(result.anuncios[0]["procedimiento"], "Selección de personal")
        self.assertTrue(result.anuncios[0]["id"].startswith("gestiona-"))
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
