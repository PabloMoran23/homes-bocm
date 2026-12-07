from __future__ import annotations

import unittest
from urllib.request import Request

from municipio.gestiona_board import parse_rows, read_board
from municipio.adapters.tibi import parse_planning_inventory


def _row(doc_id: str, title: str, date: str) -> str:
    return f'''<tr><td class="class_name"><a href="https://tibi.sedelectronica.es/preview-document/{doc_id}">{title}</a></td>
    <td class="class_folderCode">{doc_id[:8]}</td><td class="class_folderName">Procedimiento público</td>
    <td class="class_boardCategory">Anuncios</td><td class="class_description">Descripción</td>
    <td class="class_dateFrom">{date}</td></tr>'''


class TibiGestionaBoardTests(unittest.TestCase):
    def test_non_urbanism_notice_is_preserved(self):
        markup = _row("00000000-0000-0000-0000-000000000001", "Convocatoria de empleo público", "04/12/2026")
        rows = parse_rows(markup, "https://tibi.sedelectronica.es/board/")
        self.assertEqual(len(rows), 1)
        self.assertEqual(rows[0]["titulo"], "Convocatoria de empleo público")
        self.assertEqual(rows[0]["fecha_publicacion"], "2026-12-04")
        self.assertEqual(rows[0]["categoria"], "Anuncios")
        self.assertTrue(rows[0]["url"].startswith("https://tibi.sedelectronica.es/preview-document/"))

    def test_reads_more_than_one_page_and_deduplicates(self):
        first_id = "00000000-0000-0000-0000-000000000001"
        second_id = "00000000-0000-0000-0000-000000000002"
        first = (_row(first_id, "Bando sobre servicios municipales", "01/12/2026") +
                 '''<a class="more_results" onclick="wicketAjaxGet('../?page-token=2')">Mostrar más</a>''')
        second = "<ajax-response><component id=\"id10\">" + _row(second_id, "Anuncio de subvención", "02/12/2026") + "</component></ajax-response>"
        requests: list[Request] = []

        def fake_fetch(request: Request) -> str:
            requests.append(request)
            return first if len(requests) == 1 else second

        result = read_board("https://tibi.sedelectronica.es/board/", fetch=fake_fetch, sleep=lambda _: None)
        self.assertEqual(len(requests), 2)
        self.assertEqual(result.clicks, 1)
        self.assertEqual({row["documento_id"] for row in result.anuncios}, {first_id, second_id})
        self.assertFalse(result.truncated)


class TibiPlanningInventoryTests(unittest.TestCase):
    def test_extracts_only_linked_planning_records(self):
        page = '''<div class="entry-content"><h2>Planeamiento</h2>
        <a href="/wp-content/uploads/pep.pdf">Plan Especial de Protección del Pantano de Tibi</a>
        <a href="/wp-content/uploads/form.pdf">M8 Solicitud de Licencia de Obras</a>
        <a href="/informacion/proyecto-urbanizacion-finca-terol/">Proyecto Urbanización Finca Terol</a>
        </div>'''
        rows = parse_planning_inventory(page)
        self.assertEqual(len(rows), 2)
        self.assertTrue(all(row["id"].startswith("tibi-plan-") for row in rows))


if __name__ == "__main__":
    unittest.main()
