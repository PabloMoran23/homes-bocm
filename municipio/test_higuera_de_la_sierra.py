"""Deterministic tests for Higuera de la Sierra's shared Gestiona reader."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import read_board
from municipio.adapters.higuera_de_la_sierra import parse_planning_page


def _row(doc_id: str, title: str, date: str = "01/02/2024") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento</td>'
        '<td class="class_boardCategory">Ordenanzas y reglamentos</td>'
        '<td class="class_description">Descripción</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<td><a href="/preview-document/' + doc_id + '">Ver</a></td></tr>'
    )


class HigueraDeLaSierraBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        first = (
            '<table><tbody>'
            + _row("00000000-0000-0000-0000-000000000001", "Aprobación definitiva Modificación Ordenanza IBI")
            + '</tbody></table>'
        )

        def fetch(_request):
            return first

        result = read_board("https://higueradelasierra.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 1)
        record = result.anuncios[0]
        self.assertIn("IBI", record["titulo"])
        self.assertEqual(record["categoria"], "Ordenanzas y reglamentos")
        self.assertEqual(record["fecha_publicacion"], "2024-02-01")

    def test_follows_all_available_pages(self):
        first = (
            '<table><tbody>' + _row("00000000-0000-0000-0000-000000000001", "Aviso municipal")
            + '</tbody></table><a class="more_results" href="#" '
            'onclick="wicketAjaxGet(\'/next-page\')">Mostrar más</a>'
        )
        second = '<table><tbody>' + _row("00000000-0000-0000-0000-000000000002", "Convocatoria") + '</tbody></table>'
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board("https://higueradelasierra.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(visited, [
            "https://higueradelasierra.sedelectronica.es/board/",
            "https://higueradelasierra.sedelectronica.es/next-page",
        ])

    def test_planning_resolution_uses_official_date_and_detail_link(self):
        page = """<table><tr><th>Órgano</th><th>Actuación</th></tr>
        <tr><td>Consejería de Medio Ambiente</td>
        <td>PLAN ESPECIAL DE PROTECCIÓN</td><td>HUELVA</td><td></td>
        <td>HIGUERA DE LA SIERRA</td><td></td><td>Informe Ambiental Estratégico</td>
        <td>25/05/2026</td><td>IAE/HU/001/26</td><td><a href="/medioambiente/daepu/resolucions/52420">Detalle</a></td></tr>
        </table>"""
        rows = parse_planning_page(page, "https://www.juntadeandalucia.es/medioambiente/daepu/?page=1")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["fecha_acuerdo"], "2026-05-25")
        self.assertEqual(rows[0]["expediente"], "IAE/HU/001/26")
        self.assertEqual(rows[0]["url"], "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/52420")


if __name__ == "__main__":
    unittest.main()
