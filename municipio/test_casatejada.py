"""Deterministic tests for Casatejada's public Gestiona notice board."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.casatejada import CasatejadaAyuntamientoAdapter


BOARD = "https://casatejada.sedelectronica.es/board/"


def _row(document_id: str, title: str, date: str) -> str:
    return f'''
    <tr><td class="class_name"><a href="https://casatejada.sedelectronica.es/preview-document/{document_id}">{title}</a></td>
    <td class="class_folderCode">EXP-1</td>
    <td class="class_folderName">Procedimiento municipal</td>
    <td class="class_boardCategory">Anuncios</td>
    <td class="class_description">Descripción original</td>
    <td class="class_dateFrom">{date}</td></tr>
    '''


def _page(row: str, more_url: str | None = None) -> str:
    more = (
        f'<div id="pager"><a class="more_results" '
        f'onclick="wicketAjaxGet(\'{more_url}\')">Mostrar más</a></div>'
        if more_url else ""
    )
    return '<table class="AdvertisementBoardListPanel">' + row + "</table>" + more


class CasatejadaBoardTests(unittest.TestCase):
    def test_reads_paginated_union_including_non_urbanism_notice(self):
        calls: list[str] = []
        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        first = _page(
            _row(first_id, "Convocatoria Elección Juez de Paz Titular", "17/03/2026"),
            "../?page-token=2",
        )
        second = _page(
            _row(second_id, "Subvención concedida para gastos de personal", "18/03/2026")
        )

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        adapter = CasatejadaAyuntamientoAdapter("casatejada", base_url=BOARD)
        result = adapter.read_anuncios(BOARD, fetch=fetch, sleep=lambda _: None)

        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        titles = {notice["titulo"] for notice in result.anuncios}
        self.assertIn("Convocatoria Elección Juez de Paz Titular", titles)
        self.assertIn("Subvención concedida para gastos de personal", titles)
        first_notice = next(n for n in result.anuncios if n["documento_id"] == first_id)
        self.assertEqual(first_notice["fecha_publicacion"], "2026-03-17")
        self.assertEqual(first_notice["categoria"], "Anuncios")
        self.assertEqual(first_notice["procedimiento"], "Procedimiento municipal")
        self.assertEqual(first_notice["expediente"], "EXP-1")
        self.assertTrue(first_notice["url"].startswith("https://"))

    def test_parses_verified_sitex_planning_record_without_dates(self):
        page = '''<div id="divplaneamiento37054">
          <h1>Casatejada Plan General Municipal</h1>
          <table><tr><th>Ámbito territorial</th><td>Casatejada</td></tr>
          <tr><th>Estado</th><td>En trámite</td></tr>
          <tr><th>Equipo redactor</th><td>CONSULTEC</td></tr></table>
          <table><tr><th colspan="100">TRÁMITES</th></tr>
          <tr><th>No se han definido trámites hasta el momento</th></tr></table>
        </div>'''
        rows = CasatejadaAyuntamientoAdapter.parse_planning_record(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["id"], "casatejada-sitex-37054")
        self.assertEqual(rows[0]["fase"], "En trámite")
        self.assertIsNone(rows[0]["fecha"])
        self.assertIsNone(rows[0]["fecha_publicacion"])


if __name__ == "__main__":
    unittest.main()
