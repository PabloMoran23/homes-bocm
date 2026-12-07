from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.adapters.bell_lloc_d_urgell import parse_plan_page
from municipio.gestiona_board import read_board


def _row(doc_id: str, title: str, procedure: str) -> str:
    return f'''<tr>
      <td class="class_name">{title}<a href="/preview-document/{doc_id}"></a></td>
      <td class="class_folderCode">EXP-1</td>
      <td class="class_folderName">{procedure}</td>
      <td class="class_boardCategory">Anuncis</td>
      <td class="class_description">Publicació municipal</td>
      <td class="class_dateFrom">06/12/2026</td>
    </tr>'''


class BellLlocAdapterTests(unittest.TestCase):
    def test_planning_inventory_has_no_inferred_dates_or_coordinates(self):
        page = '''<h1><a>POUM</a></h1>
          <a href="http://ptop.gencat.cat/rpucportal/AppJava/cercaExpedient.do?reqCode=cerca&amp;municipiSel=25048&amp;">RPUC</a>'''
        rows = parse_plan_page(page)
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["codigo_ine"], "25048")
        self.assertIsNone(rows[0]["fecha_publicacion"])
        self.assertIsNone(rows[0]["lat"])

    def test_shared_reader_keeps_non_urbanism_notice_and_reads_next_page(self):
        id1 = "11111111-1111-4111-8111-111111111111"
        id2 = "22222222-2222-4222-8222-222222222222"
        first = (
            '<table>' + _row(id1, "Convocatòria de personal", "Selecció de personal") + '</table>'
            '<div class="more_results" id="pager"><a onclick="wicketAjaxGet(\'/next-page\')">More</a></div>'
        )
        second = '<table>' + _row(id2, "Aprovació inicial del POUM", "Planejament urbanístic") + '</table>'
        responses = iter((first, second))
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return next(responses)

        result = read_board(
            "https://bell-lloc.eadministracio.cat/board/",
            fetch=fake_fetch,
            sleep=lambda _: None,
        )
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[0]["procedimiento"], "Selecció de personal")
        self.assertEqual(result.anuncios[0]["fecha_publicacion"], "2026-12-06")
        self.assertEqual(result.anuncios[1]["titulo"], "Aprovació inicial del POUM")


if __name__ == "__main__":
    unittest.main()
