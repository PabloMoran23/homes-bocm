from __future__ import annotations

import unittest
import urllib.request

from municipio.adapters.a_fonsagrada import AFonsagradaAyuntamientoAdapter
from municipio.gestiona_board import read_board


def _row(title: str, doc_id: str, category: str, description: str) -> str:
    return (
        '<tr><td class="class_name">' + title + '</td>'
        '<td class="class_folderCode">EXP-1</td>'
        '<td class="class_folderName">Procedemento xenérico</td>'
        '<td class="class_boardCategory">' + category + '</td>'
        '<td class="class_description">' + description + '</td>'
        '<td class="class_dateFrom">06/12/2026</td>'
        '<a href="/preview-document/' + doc_id + '">documento</a></tr>'
    )


class AFonsagradaAdapterTests(unittest.TestCase):
    def test_planning_inventory_row_is_parsed_without_invented_coordinates(self):
        html = """
        <table><tr><td>27018</td><td>Fonsagrada, A</td>
        <td>Plan general de ordenación municipal</td><td>2019-07-03</td>
        <td>Planeamiento general adaptado a la LSG</td>
        <td><a href="inventario.php?inv=1&amp;idconcello=27018">inventario</a></td></tr></table>
        """
        row = AFonsagradaAyuntamientoAdapter.parse_planning(html)[0]
        self.assertEqual(row["codigo_ine"], "27018")
        self.assertEqual(row["fecha_aprob"], "2019-07-03")
        self.assertEqual(row["lat"], None)
        self.assertIn("inventario.php?inv=1&idconcello=27018", row["url_documento"])

    def test_notice_parser_keeps_non_urbanism_notice_and_original_metadata(self):
        html = _row(
            "ACTA DEL PLENO 2026-0011 [Borrador de acta]",
            "00000000-0000-4000-8000-000000000001",
            "Anuncios",
            "Acta de pleno",
        )
        result = read_board(
            "https://concelloafonsagrada.sedelectronica.es/board/",
            delay_s=0,
            fetch=lambda request: html,
        )
        self.assertEqual(len(result.anuncios), 1)
        notice = result.anuncios[0]
        self.assertEqual(notice["titulo"], "ACTA DEL PLENO 2026-0011 [Borrador de acta]")
        self.assertEqual(notice["categoria"], "Anuncios")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-06")
        self.assertTrue(notice["url"].startswith("https://"))

    def test_gestiona_reader_visits_multiple_pages_and_deduplicates(self):
        board = "https://concelloafonsagrada.sedelectronica.es/board/"
        one = _row("Acta de pleno", "00000000-0000-4000-8000-000000000001", "Anuncios", "Acta")
        two = _row("Subvención cultural", "00000000-0000-4000-8000-000000000002", "Subvencións", "Convocatoria")
        page1 = one + '<a class="more_results" onclick="wicketAjaxGet(\'/next1\')">Más</a>'
        page2 = (
            '<ajax-response><component id="rows">' + two.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")
            + '</component><component id="pager"><a id="pager" class="more_results" onclick="wicketAjaxGet(\'/next2\')">Más</a>'
            + '</component></ajax-response>'
        )
        terminal = (
            '<ajax-response><component id="rows"></component>'
            '<component id="pager">&lt;div id="pager" style="display:none"&gt;&lt;/div&gt;</component>'
            '</ajax-response>'
        )
        replies = iter((page1, page2, terminal))

        def fake_fetch(request: urllib.request.Request) -> str:
            return next(replies)

        result = read_board(board, delay_s=0, fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(result.clicks, 2)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual({row["categoria"] for row in result.anuncios}, {"Anuncios", "Subvencións"})


if __name__ == "__main__":
    unittest.main()
