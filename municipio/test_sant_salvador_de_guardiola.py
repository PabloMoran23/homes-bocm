from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, procedure: str = "", description: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">' + procedure + '</td>'
        '<td class="class_folderName">' + procedure + '</td>'
        '<td class="class_boardCategory">Anuncis</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">05/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">document</a></td></tr>'
    )


class SantSalvadorDeGuardiolaBoardTests(unittest.TestCase):
    def test_keeps_non_urbanism_notices_and_reads_multiple_pages(self):
        board = "https://santsalvadordeguardiola.eadministracio.cat/board"
        first = (
            '<html><body><table>'
            + _row("11111111-1111-4111-8111-111111111111", "Convocatòria de plaça d'auxiliar", "RRHH/2026", "Procés selectiu")
            + '</table><a class="more_results" onclick="wicketAjaxGet(\'/board?cursor=2\')">Mostrar més</a></body></html>'
        )
        second = (
            '<html><body><table>'
            + _row("22222222-2222-4222-8222-222222222222", "Aprovació inicial del POUM", "URB/2026", "Planejament")
            + '</table></body></html>'
        )
        responses = [first, second]
        requests = []

        def fetch(request):
            requests.append(request)
            return responses.pop(0)

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)

        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([row["titulo"] for row in result.anuncios], [
            "Convocatòria de plaça d'auxiliar",
            "Aprovació inicial del POUM",
        ])
        self.assertEqual(result.anuncios[0]["expediente"], "RRHH/2026")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-05")


if __name__ == "__main__":
    unittest.main()
