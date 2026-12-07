"""Deterministic tests for Chucena sources and shared Gestiona pagination."""
import unittest

from municipio.adapters.chucena import parse_planning_inventory
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, extra: str = "") -> str:
    return (
        '<tr><td class="class_name">' + title + "</td>"
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Selecciones de Personal</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">Publicación municipal</td>'
        '<td class="class_dateFrom">20/11/2026</td>'
        '<a href="https://chucena.sedelectronica.es/preview-document/' + doc_id
        + '">' + title + "</a>" + extra + "</tr>"
    )


class ChucenaSourcesTest(unittest.TestCase):
    def test_planning_inventory_uses_only_official_linked_document(self):
        html = (
            '<a href="/plan.pdf">PGOU_ADAPTACION NNSS_LOUA</a>'
            '<a href="https://example.org/PGOU_ADAPTACION.pdf">PGOU_ADAPTACION</a>'
        )
        rows = parse_planning_inventory(html)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "21030")
        self.assertEqual(
            rows[0]["url_documento"],
            "https://www.chucena.es/plan.pdf",
        )
        self.assertIsNone(rows[0]["fecha_publicacion"])

    def test_notice_capture_keeps_non_urbanism_notice_and_paginates(self):
        first_id = "02ac7850-84d7-4572-9874-67f864f9ed1b"
        second_id = "11961828-fab5-4c70-bd37-8db7a66b02eb"
        first = (
            '<table>' + _row(first_id, "Acta valoración de selección de personal")
            + '</table><a class="more_results" '
            "onclick=\"wicketAjaxGet('/next-page')\">Más publicaciones</a>"
        )
        second = '<table>' + _row(second_id, "Anuncio de aprobación inicial") + "</table>"
        visited = []

        def fetch(request):
            visited.append(request.full_url)
            return first if request.full_url.endswith("/board/") else second

        result = read_board(
            "https://chucena.sedelectronica.es/board/",
            fetch=fetch,
            sleep=lambda _delay: None,
            delay_s=0,
        )
        self.assertEqual(len(visited), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        employment = next(r for r in result.anuncios if r["documento_id"] == first_id)
        self.assertIn("selección de personal", employment["titulo"].lower())
        self.assertEqual(employment["procedimiento"], "Selecciones de Personal")
        self.assertEqual(employment["fecha_publicacion"], "2026-11-20")


if __name__ == "__main__":
    unittest.main()
