"""Deterministic contract tests for Viñuela's shared Gestiona board."""
from __future__ import annotations

import unittest

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.vinuela import parse_planning_record


def _row(doc_id: str, title: str, date: str = "04/12/2026") -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">651/2026</td>'
        '<td class="class_folderName">Procedimiento Genérico</td>'
        '<td class="class_boardCategory">Anuncios</td>'
        '<td class="class_description">' + title + ' - información pública</td>'
        '<td class="class_dateFrom">' + date + '</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class VinuelaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        page = _row("733569cb-51d7-4d92-b9a3-0aa5e27398a5", "Anuncio de calificaciones")
        rows = parse_rows(page, "https://lavinuela.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Anuncio de calificaciones")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertEqual(rows[0]["procedimiento"], "Procedimiento Genérico")
        self.assertTrue(rows[0]["url"].startswith("https://"))

    def test_wicket_pagination_collects_all_rows(self):
        board = "https://lavinuela.sedelectronica.es/board/"
        first = (
            '<table>' + _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo")
            + '</table><a class="more_results" id="pager" href="#" '
            'onclick="wicketAjaxGet(\'../?x=next\')">Mostrar más</a>'
        )
        response = (
            '<ajax-response><component id="rows"><![CDATA['
            + _row("00000000-0000-0000-0000-000000000002", "Aviso de cobranza")
            + ']]></component><component id="pager"><![CDATA['
            '<div id="pager" style="display:none"></div>'
            ']]></component></ajax-response>'
        )
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return first if len(calls) == 1 else response

        result = read_board(board, fetch=fetch, delay_s=0, sleep=lambda _: None)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual({row["titulo"] for row in result.anuncios}, {
            "Convocatoria de empleo", "Aviso de cobranza"
        })

    def test_official_planning_record_preserves_resolution_date_and_attachment(self):
        page = """
        <main><p>Actuación: PLAN BÁSICO DE ORDENACIÓN MUNICIPAL DE LA VIÑUELA</p>
        <p>Provincia: MÁLAGA</p><p>Municipio: VIÑUELA</p>
        <p>Fecha de Resolución: 28/10/2025</p>
        <p>Número de Expediente: EA/MA/16/25</p>
        <table><tr><td>Admisión/ Inadmisión Trámite</td><td>28/10/2025</td>
        <td><a href="downloadFile/b1b18984-bedc-11f0-98a0-df4c49669e90">Documento</a></td></tr></table>
        </main>
        """
        [row] = parse_planning_record(page, "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/51380")
        self.assertEqual(row["fecha_resolucion"], "2025-10-28")
        self.assertEqual(row["expediente"], "EA/MA/16/25")
        self.assertEqual(row["documentos"][0]["url"],
                         "https://www.juntadeandalucia.es/medioambiente/daepu/resolucions/downloadFile/b1b18984-bedc-11f0-98a0-df4c49669e90")


if __name__ == "__main__":
    unittest.main()
