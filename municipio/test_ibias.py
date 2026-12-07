from __future__ import annotations

import unittest
import urllib.request
from pathlib import Path

from municipio.adapters.ibias import IbiasAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<td><a href="/preview-document/' + doc_id + '">Documento</a></td></tr>'
    )


class IbiasAdapterTests(unittest.TestCase):
    def test_planning_record_uses_official_document_and_explicit_date(self):
        row = IbiasAyuntamientoAdapter.planning_rows()[0]
        self.assertEqual(row["titulo"], "Normas Subsidiarias de Ibias")
        self.assertEqual(row["fecha_publicacion"], "1999-02-27")
        self.assertTrue(row["url"].startswith("https://"))

    def test_non_urbanism_notice_is_not_filtered(self):
        from municipio.gestiona_board import parse_rows

        rows = parse_rows(_row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Bolsa de empleo municipal"), IbiasAyuntamientoAdapter.BOARD_URL)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo")
        self.assertEqual(rows[0]["categoria"], "Anuncios")

    def test_shared_reader_visits_all_pages(self):
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo", "Puesto municipal") + '</table>'
            '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next\')">Mostrar más</a>'
        )
        second = (
            '<ajax-response><component id="items"><![CDATA['
            '<table>' + _row("00000000-0000-0000-0000-000000000002", "Ordenanza fiscal", "Información pública") + '</table>'
            '<a id="pager" class="more_results" onclick="wicketAjaxGet(\'/last\')">Mostrar más</a>'
            ']]></component></ajax-response>'
        )
        final = (
            '<ajax-response><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        pages = iter((first, second, final))
        requested = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return next(pages)

        result = read_board(IbiasAyuntamientoAdapter.BOARD_URL, delay_s=0, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(requested, [IbiasAyuntamientoAdapter.BOARD_URL, "https://ibias.sedelectronica.es/next", "https://ibias.sedelectronica.es/last"])


if __name__ == "__main__":
    unittest.main()
