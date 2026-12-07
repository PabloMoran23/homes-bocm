from __future__ import annotations

import unittest
from unittest.mock import patch

from municipio.adapters.benifairo_de_la_valldigna import (
    BOARD_URL,
    _planning_records,
    _shared_reader_html,
    BenifairoDeLaValldignaAdapter,
)
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, date: str = "") -> str:
    return f'''<tr><td class="class_name"><a class="gIconLink" href="{BOARD_URL.rstrip('/')}/preview-document/{doc_id}" title="{title}">{title}</a></td>
<td class="class_folderCode">EXP/1</td><td class="class_folderName">Procedimiento</td>
<td class="class_boardCategory">Anuncis</td><td class="class_description">Descripción</td>
<td class="class_dateFrom">{date}</td></tr>'''


class BenifairoAdapterTests(unittest.TestCase):
    def test_reads_non_urban_notice(self):
        html = "<table>" + _row("aaaaaaaa-aaaa-aaaa-aaaa-aaaaaaaaaaaa", "Comunicació celebració eleccions", "19/11/2026") + "</table>"
        board = read_board(BOARD_URL, fetch=lambda request: _shared_reader_html(html), delay_s=0)
        self.assertFalse(board.truncated)
        self.assertEqual(len(board.anuncios), 1)
        self.assertEqual(board.anuncios[0]["titulo"], "Comunicació celebració eleccions")
        self.assertEqual(board.anuncios[0]["fecha_publicacion"], "2026-11-19")
        self.assertTrue(board.anuncios[0]["url"].startswith("https://"))

    def test_reads_all_pages_through_shared_reader(self):
        first = (
            '<div id="pager"><a class="more_results" href="?ajax=2" '
            'onclick="wicketAjaxGet(\'?ajax=2\')">Más</a></div><table>'
            + _row("bbbbbbbb-bbbb-bbbb-bbbb-bbbbbbbbbbbb", "Anuncio de convocatoria", "04/12/2026")
            + "</table>"
        )
        second = "<table>" + _row("cccccccc-cccc-cccc-cccc-cccccccccccc", "Comunicació celebració eleccions", "19/11/2026") + "</table>"
        calls = []

        def fetch(request):
            calls.append(request.full_url)
            return _shared_reader_html(first if len(calls) == 1 else second)

        board = read_board(BOARD_URL, fetch=fetch, delay_s=0)
        self.assertEqual(len(calls), 2)
        self.assertEqual(board.clicks, 1)
        self.assertFalse(board.truncated)
        self.assertEqual({row["titulo"] for row in board.anuncios}, {"Anuncio de convocatoria", "Comunicació celebració eleccions"})

    def test_reads_official_planning_inventory_links(self):
        page = '''<table><tr><td>Benifairó de la Valldigna</td><td>46059</td></tr></table>
        <a href="/Documents/planes_LOTUP/46/LOTUP460594AcuerdoPlenario.pdf">Documento</a>
        <a href="/Documents/planes_PLPIF/46/PLPIF460594.zip">Documento</a>
        <a href="/Documents/planes_quema/46/PLQ460594/Resumen_PLQ.pdf">Documento</a>'''
        rows = _planning_records(page)
        self.assertEqual(len(rows), 3)
        self.assertEqual({row["codigo_ine"] for row in rows}, {"46059"})
        self.assertEqual(len({row["id"] for row in rows}), 3)

    def test_adapter_delegates_to_shared_reader(self):
        adapter = BenifairoDeLaValldignaAdapter(slug="benifairo-de-la-valldigna")
        expected = object()
        with patch("municipio.adapters.benifairo_de_la_valldigna.read_board", return_value=expected) as reader:
            self.assertIs(adapter.read_anuncios(BOARD_URL), expected)
            reader.assert_called_once()


if __name__ == "__main__":
    unittest.main()
