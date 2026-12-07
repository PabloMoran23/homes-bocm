"""Deterministic parser coverage for the Els Poblets Gestiona board."""

import unittest

from municipio.gestiona_board import parse_rows, read_board


BOARD = "https://elspoblets.sedelectronica.es/board/"


def row(doc_id, title, expediente, procedure, category, description, date):
    return f'''<tr><td class="class_name">{title}</td>
    <td class="class_folderCode">{expediente}</td>
    <td class="class_folderName">{procedure}</td>
    <td class="class_boardCategory">{category}</td>
    <td class="class_description">{description}</td>
    <td class="class_dateFrom">{date}</td>
    <td><a href="https://elspoblets.sedelectronica.es/preview-document/{doc_id}">PDF</a></td></tr>'''


class ElsPobletsBoardTests(unittest.TestCase):
    def test_non_urban_planning_notice_preserves_published_metadata(self):
        html = row(
            "1a1a8612-3ab0-46e3-bfd3-6c3ef5a1afd7",
            "Anunci resultats prova selectiva",
            "675/2026",
            "Seleccions de Personal",
            "Ocupació pública",
            "Resultats de la prova selectiva",
            "04/12/2026",
        )
        (notice,) = parse_rows(html, BOARD)
        self.assertEqual(notice["titulo"], "Anunci resultats prova selectiva")
        self.assertEqual(notice["expediente"], "675/2026")
        self.assertEqual(notice["procedimiento"], "Seleccions de Personal")
        self.assertEqual(notice["categoria"], "Ocupació pública")
        self.assertEqual(notice["fecha_publicacion"], "2026-12-04")
        self.assertEqual(
            notice["url"],
            "https://elspoblets.sedelectronica.es/preview-document/1a1a8612-3ab0-46e3-bfd3-6c3ef5a1afd7",
        )

    def test_reader_follows_more_results_and_deduplicates(self):
        first = row("00000000-0000-0000-0000-000000000001", "Aviso municipal", "1/2026", "General", "Anuncis", "Aviso", "02/12/2026")
        second = row("00000000-0000-0000-0000-000000000002", "Presupuesto municipal", "2/2026", "Presupuesto", "Pressupost", "Aprobación inicial", "03/12/2026")
        first_page = f'''<html><table>{first}</table><div class="more_results" id="pager">
          <a onclick="wicketAjaxGet('../?page=2')">more</a></div></html>'''
        second_page = f"<ajax-response>{second}{first}</ajax-response>"
        requested = []

        def fetch(request):
            requested.append(request.full_url)
            return first_page if len(requested) == 1 else second_page

        result = read_board(BOARD, fetch=fetch, sleep=lambda _delay: None)
        self.assertEqual(len(requested), 2)
        self.assertEqual(result.clicks, 1)
        self.assertFalse(result.truncated)
        self.assertEqual(len(result.anuncios), 2)
        self.assertEqual(result.anuncios[1]["fecha_publicacion"], "2026-12-03")


if __name__ == "__main__":
    unittest.main()
