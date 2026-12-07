"""Deterministic tests for Castroverde's shared Gestiona board integration."""
from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.castroverde import CastroverdeAyuntamientoAdapter, parse_planning_records
from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://concellocastroverde.sedelectronica.es/board/"


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
    <td class="class_folderCode">{doc_id[:8]}</td><td class="class_folderName">Procedemento Xenérico</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Detalle {title}</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class CastroverdeBoardTests(unittest.TestCase):
    def test_parser_keeps_non_urbanism_notice_and_official_metadata(self):
        page = _row("11111111-1111-4111-8111-111111111111", "BANDO RECOLLIDA DE CABALOS", "19/08/2026")
        records = parse_rows(page, BOARD)
        self.assertEqual(len(records), 1)
        self.assertEqual(records[0]["titulo"], "BANDO RECOLLIDA DE CABALOS")
        self.assertEqual(records[0]["fecha_publicacion"], "2026-08-19")
        self.assertEqual(records[0]["categoria"], "Anuncios")
        self.assertEqual(records[0]["procedimiento"], "Procedemento Xenérico")
        self.assertEqual(records[0]["url"], "https://concellocastroverde.sedelectronica.es/preview-document/11111111-1111-4111-8111-111111111111")

    def test_shared_reader_visits_multiple_pages(self):
        first_id = "11111111-1111-4111-8111-111111111111"
        second_id = "22222222-2222-4222-8222-222222222222"
        first = (_row(first_id, "BANDO RECOLLIDA DE CABALOS", "19/08/2026") +
                 '<a class="more_results" href="#" onclick="wicketAjaxGet(\'/board/page2\')">Máis publicacións</a>')
        second = _row(second_id, "ACTA DE SESIÓN", "20/08/2026")
        calls = []

        def fetch(request: Request) -> str:
            calls.append(request.full_url)
            return first if len(calls) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["titulo"], "ACTA DE SESIÓN")

    def test_adapter_delegates_to_shared_reader(self):
        adapter = CastroverdeAyuntamientoAdapter("castroverde", {"request_delay_s": 0}, BOARD)
        self.assertEqual(adapter.slug, "castroverde")

    def test_siotuga_planning_record_keeps_only_documented_dates(self):
        rows = parse_planning_records('[{"id":"26345","docnome":"PLAN XERAL DE ORDENACIÓN MUNICIPAL",'
                                      '"figura":"Plan Xeral de Ordenación Municipal","fechaaddef":"2008-03-14",'
                                      '"fechabop":"2008-04-29","fechadog":"2008-04-07",'
                                      '"fechanormativabop":"2008-04-29","incidencias_iuris":null}]')
        self.assertEqual(rows[0]["id"], "siotuga-27011-26345")
        self.assertEqual(rows[0]["fecha_aprob"], "2008-03-14")
        self.assertEqual(rows[0]["fecha_bop"], "2008-04-29")
        self.assertEqual(rows[0]["fecha_dog"], "2008-04-07")
        self.assertIsNone(rows[0]["incidencias_juridicas"])


if __name__ == "__main__":
    unittest.main()
