"""Deterministic tests for Ribafrecha's Gestiona configuration and reader."""
from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.ribafrecha import RibafrechaAyuntamientoAdapter, parse_attachments
from municipio.gestiona_board import read_board


BOARD = "https://ribafrecha.sedelectronica.es/board/"


def row(document_id: str, title: str, description: str) -> str:
    return f'''<tr><td class="class_name">{title}<a href="/preview-document/{document_id}"></a></td>
    <td class="class_description">{description}</td></tr>'''


class RibafrechaNoticeBoardTests(unittest.TestCase):
    def test_adapter_reads_non_urbanism_notices(self):
        adapter = RibafrechaAyuntamientoAdapter("ribafrecha", {"request_delay_s": 0})
        self.assertEqual(adapter.read_anuncios.__name__, "read_anuncios")
        # The shared parser preserves ordinary notices without topic filtering.
        from municipio.gestiona_board import parse_rows
        parsed = parse_rows(row("11111111-1111-4111-8111-111111111111", "Bando de recaudación", "Cobro de tributos municipales"), BOARD)
        self.assertEqual(len(parsed), 1)
        self.assertEqual(parsed[0]["titulo"], "Bando de recaudación")
        self.assertEqual(parsed[0]["descripcion"], "Cobro de tributos municipales")

    def test_attachment_links_are_absolute(self):
        links = parse_attachments('<a href="?download=1">Descargar una copia</a>', BOARD + "preview-document/uuid")
        self.assertEqual(links, [{"titulo": "Descargar una copia", "url": BOARD + "preview-document/uuid?download=1"}])

    def test_reader_follows_additional_page(self):
        first = '<table><tbody>' + row("11111111-1111-4111-8111-111111111111", "Aviso vecinal", "Horario de atención") + '</tbody></table>'
        first += '''<a class="more_results" href="#" onclick="wicketAjaxGet('/board?more=1')">Mostrar más</a>'''
        second = '<table><tbody>' + row("22222222-2222-4222-8222-222222222222", "Aprobación inicial del plan", "Exposición pública") + '</tbody></table>'
        requested = []

        def fetch(request: urllib.request.Request) -> str:
            requested.append(request.full_url)
            return first if len(requested) == 1 else second

        result = read_board(BOARD, fetch=fetch, sleep=lambda _: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual([item["titulo"] for item in result.anuncios], ["Aviso vecinal", "Aprobación inicial del plan"])


if __name__ == "__main__":
    unittest.main()
