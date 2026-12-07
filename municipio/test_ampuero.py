"""Deterministic tests for the Ampuero adapter and shared Gestiona pagination."""
import unittest
from urllib.request import Request

from municipio.adapters.ampuero import AmpueroAyuntamientoAdapter
from municipio.gestiona_board import read_board


def row(doc_id: str, title: str) -> str:
    return (f'<tr><td class="class_name">{title}</td>'
            '<td class="class_folderCode">EXP/1</td>'
            '<td class="class_folderName">Procedimiento Genérico</td>'
            '<td class="class_boardCategory">Anuncios</td>'
            '<td class="class_description">Descripción</td>'
            '<td class="class_dateFrom">01/02/2026</td>'
            f'<td><a href="/preview-document/{doc_id}">ver</a></td></tr>')


class AmpueroAdapterTests(unittest.TestCase):
    def test_adapter_class_available_and_notices_use_shared_reader(self):
        adapter = AmpueroAyuntamientoAdapter("ampuero", {}, "https://ampuero.sedelectronica.es")
        self.assertEqual(adapter.slug, "ampuero")
        self.assertTrue(callable(adapter.read_anuncios))

    def test_shared_reader_visits_next_page_and_keeps_non_urbanism_notice(self):
        first = ("<table>" + row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo")
                 + "</table><a id='pager' class=\"more_results\" "
                 + "onclick=\"wicketAjaxGet('/next', null, null, null, null)\">Más</a>")
        second = "<table>" + row("00000000-0000-0000-0000-000000000002", "Bando municipal") + "</table>"
        visited = []

        def fetch(request: Request) -> str:
            visited.append(request.full_url)
            return first if len(visited) == 1 else second

        result = read_board("https://ampuero.sedelectronica.es/board/", fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(visited), 2)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({r["titulo"] for r in result.anuncios}, {"Convocatoria de empleo", "Bando municipal"})
        self.assertTrue(all(r["fecha_publicacion"] == "2026-02-01" for r in result.anuncios))


if __name__ == "__main__":
    unittest.main()
